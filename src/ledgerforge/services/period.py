"""Period management: derive fiscal year/period from date, check if period is open."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.models import PostingPeriod


def get_fiscal_year_and_period(posting_date: date) -> tuple[int, int]:
    """Derive fiscal_year and period_number from posting_date (K4 calendar year)."""
    return posting_date.year, posting_date.month


async def is_period_open(
    session: AsyncSession,
    company_code_id: int,
    fiscal_year: int,
    period_number: int,
) -> bool:
    """Check if the posting period is open for posting."""
    result = await session.execute(
        select(PostingPeriod).where(
            PostingPeriod.company_code_id == company_code_id,
            PostingPeriod.fiscal_year == fiscal_year,
            PostingPeriod.period_number == period_number,
        )
    )
    period = result.scalar_one_or_none()
    return period is not None and period.status == "OPEN"
