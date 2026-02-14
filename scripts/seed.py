#!/usr/bin/env python3
"""Seed master data for LedgerForge MVP."""

import asyncio
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.core.db import async_session_factory
from ledgerforge.models import (
    CompanyCode,
    DocumentType,
    FiscalYearVariant,
    GLAccount,
    NumberRange,
    PostingPeriod,
)


async def seed() -> None:
    async with async_session_factory() as session:
        # Check if already seeded
        result = await session.execute(select(FiscalYearVariant).limit(1))
        if result.scalar_one_or_none():
            print("Master data already exists. Skipping seed.")
            return

        # 1. Fiscal year variant (calendar year, 12 periods)
        fyv = FiscalYearVariant(code="K4", periods_per_year=12)
        session.add(fyv)
        await session.flush()

        # 2. Company code
        cc = CompanyCode(
            code="1000",
            currency="JPY",
            fiscal_year_variant_id=fyv.id,
        )
        session.add(cc)
        await session.flush()

        # 3. Posting periods for current year and previous year (1-12, all OPEN)
        for year in (date.today().year - 1, date.today().year):
            for p in range(1, 13):
                session.add(
                    PostingPeriod(
                        company_code_id=cc.id,
                        fiscal_year=year,
                        period_number=p,
                        status="OPEN",
                    )
                )
        await session.flush()

        # 4. Document type (SA = standard entry)
        dt = DocumentType(
            company_code_id=cc.id,
            code="SA",
            description="Standard entry",
        )
        session.add(dt)
        await session.flush()

        # 5. Number range for SA + current year
        session.add(
            NumberRange(
                document_type_id=dt.id,
                fiscal_year=date.today().year,
                current_number=0,
            )
        )

        # 6. GL Accounts (basic BS/PL)
        accounts = [
            ("100000", "現金", "BS", False),
            ("110000", "普通預金", "BS", False),
            ("120000", "売掛金", "BS", True),
            ("130000", "買掛金", "BS", True),
            ("200000", "固定資産", "BS", False),
            ("300000", "資本金", "BS", False),
            ("400000", "売上高", "PL", False),
            ("500000", "仕入高", "PL", False),
            ("600000", "諸経費", "PL", False),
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

        await session.commit()
        print("Seed completed.")


if __name__ == "__main__":
    asyncio.run(seed())
