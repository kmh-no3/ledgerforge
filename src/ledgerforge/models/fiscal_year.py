from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ledgerforge.core.db import Base


class FiscalYearVariant(Base):
    __tablename__ = "fiscal_year_variants"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    periods_per_year: Mapped[int] = mapped_column(default=12, nullable=False)


class PostingPeriod(Base):
    __tablename__ = "posting_periods"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_code_id: Mapped[int] = mapped_column(ForeignKey("company_codes.id"), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    period_number: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="OPEN", nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "company_code_id", "fiscal_year", "period_number",
            name="uq_posting_period_cc_fy_p",
        ),
    )
