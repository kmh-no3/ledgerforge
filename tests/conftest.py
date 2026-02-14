"""Pytest configuration and fixtures."""

import asyncio
from datetime import date

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from ledgerforge.api.main import app
from ledgerforge.core.db import Base, get_db
from ledgerforge.core.config import settings

from ledgerforge.models import (
    CompanyCode,
    DocumentType,
    FiscalYearVariant,
    GLAccount,
    NumberRange,
    PostingPeriod,
)


TEST_DATABASE_URL = settings.database_url.replace(
    "/ledgerforge", "/ledgerforge_test"
)


def _make_engine():
    return create_async_engine(TEST_DATABASE_URL, echo=False)


def _make_session_factory(eng):
    return sessionmaker(
        eng,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )




async def seed_test_data(session: AsyncSession) -> None:
    """Insert master data for tests."""
    fyv = FiscalYearVariant(code="K4", periods_per_year=12)
    session.add(fyv)
    await session.flush()

    cc = CompanyCode(code="1000", currency="JPY", fiscal_year_variant_id=fyv.id)
    session.add(cc)
    await session.flush()

    for year in (2025, 2026):
        for p in range(1, 13):
            # Period 1 of 2025 is CLOSED for testing
            status = "CLOSED" if (year == 2025 and p == 1) else "OPEN"
            session.add(
                PostingPeriod(
                    company_code_id=cc.id,
                    fiscal_year=year,
                    period_number=p,
                    status=status,
                )
            )
    await session.flush()

    dt = DocumentType(
        company_code_id=cc.id,
        code="SA",
        description="Standard entry",
    )
    session.add(dt)
    await session.flush()

    session.add(
        NumberRange(document_type_id=dt.id, fiscal_year=2025, current_number=0)
    )
    session.add(
        NumberRange(document_type_id=dt.id, fiscal_year=2026, current_number=0)
    )

    accounts = [
        ("100000", "現金", "BS", False),
        ("110000", "普通預金", "BS", False),
        ("120000", "売掛金", "BS", True),
        ("130000", "買掛金", "BS", True),
        ("400000", "売上高", "PL", False),
    ]
    for code, name, acc_type, oi in accounts:
        session.add(
            GLAccount(
                company_code_id=cc.id,
                account_code=code,
                name=name,
                account_type=acc_type,
                open_item_managed=oi,
            )
        )
    await session.flush()


@pytest_asyncio.fixture
async def db_engine():
    eng = _make_engine()
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    factory = _make_session_factory(db_engine)
    async with factory() as session:
        await seed_test_data(session)
        await session.commit()

    async with factory() as session:
        yield session

    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db_session, db_engine):
    factory = _make_session_factory(db_engine)

    async def override_get_db():
        async with factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
