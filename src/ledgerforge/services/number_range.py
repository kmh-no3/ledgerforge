"""Number range: get next document number for company_code + fiscal_year + document_type."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.models import NumberRange


async def get_next_number(
    session: AsyncSession,
    document_type_id: int,
    fiscal_year: int,
) -> int:
    """
    Get and increment the next document number.
    Uses SELECT FOR UPDATE for concurrent safety.
    """
    result = await session.execute(
        select(NumberRange)
        .where(
            NumberRange.document_type_id == document_type_id,
            NumberRange.fiscal_year == fiscal_year,
        )
        .with_for_update()
    )
    nr = result.scalar_one_or_none()
    if nr is None:
        nr = NumberRange(
            document_type_id=document_type_id,
            fiscal_year=fiscal_year,
            current_number=0,
        )
        session.add(nr)
        await session.flush()

    nr.current_number += 1
    return nr.current_number


def format_document_number(document_type_code: str, fiscal_year: int, seq: int) -> str:
    """Format document number (e.g. SA-2025-000001)."""
    return f"{document_type_code}-{fiscal_year}-{seq:06d}"
