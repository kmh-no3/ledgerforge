"""Journal entry service: post, reverse, and business rule validation."""

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.models import (
    DocumentType,
    GLAccount,
    JournalEntryHeader,
    JournalEntryItem,
)
from ledgerforge.services.number_range import format_document_number, get_next_number
from ledgerforge.services.period import get_fiscal_year_and_period, is_period_open


class JournalEntryError(Exception):
    pass


def _validate_balance(items: list[dict]) -> None:
    """Validate debit total = credit total per currency."""
    totals: dict[str, tuple[Decimal, Decimal]] = {}
    for it in items:
        curr = it.get("currency", "JPY")
        if curr not in totals:
            totals[curr] = (Decimal("0"), Decimal("0"))
        d, c = totals[curr]
        totals[curr] = (
            d + Decimal(str(it.get("debit_amount", 0))),
            c + Decimal(str(it.get("credit_amount", 0))),
        )
    for curr, (debit, credit) in totals.items():
        if debit != credit:
            raise JournalEntryError(
                f"Debit/credit mismatch for {curr}: debit={debit}, credit={credit}"
            )


async def post_journal_entry(
    session: AsyncSession,
    company_code_id: int,
    document_type_code: str,
    posting_date: date,
    items: list[dict],
) -> JournalEntryHeader:
    """
    Post a journal entry. Validates balance and period, assigns document number.
    """
    _validate_balance(items)
    fiscal_year, period_number = get_fiscal_year_and_period(posting_date)
    if not await is_period_open(session, company_code_id, fiscal_year, period_number):
        raise JournalEntryError(
            f"Period {fiscal_year}-{period_number} is closed for posting"
        )

    # Resolve document type
    result = await session.execute(
        select(DocumentType).where(
            DocumentType.company_code_id == company_code_id,
            DocumentType.code == document_type_code,
        )
    )
    doc_type = result.scalar_one_or_none()
    if doc_type is None:
        raise JournalEntryError(f"Document type '{document_type_code}' not found")

    seq = await get_next_number(session, doc_type.id, fiscal_year)
    document_number = format_document_number(document_type_code, fiscal_year, seq)

    header = JournalEntryHeader(
        company_code_id=company_code_id,
        document_type_id=doc_type.id,
        document_number=document_number,
        posting_date=posting_date,
        status="POSTED",
        reversal_of_id=None,
    )
    session.add(header)
    await session.flush()

    for it in items:
        item = JournalEntryItem(
            header_id=header.id,
            gl_account_id=it["gl_account_id"],
            debit_amount=Decimal(str(it.get("debit_amount", 0))),
            credit_amount=Decimal(str(it.get("credit_amount", 0))),
            currency=it.get("currency", "JPY"),
        )
        session.add(item)
    await session.flush()

    return header


async def reverse_journal_entry(
    session: AsyncSession,
    original_header_id: int,
    posting_date: date,
) -> JournalEntryHeader:
    """
    Create a reversal entry (new document with debits/credits swapped).
    """
    result = await session.execute(
        select(JournalEntryHeader).where(
            JournalEntryHeader.id == original_header_id
        )
    )
    orig = result.scalar_one_or_none()
    if orig is None:
        raise JournalEntryError(f"Journal entry {original_header_id} not found")
    if orig.reversal_of_id is not None:
        raise JournalEntryError("Cannot reverse a reversal entry")

    fiscal_year, period_number = get_fiscal_year_and_period(posting_date)
    if not await is_period_open(session, orig.company_code_id, fiscal_year, period_number):
        raise JournalEntryError(
            f"Period {fiscal_year}-{period_number} is closed for posting"
        )

    doc_type_result = await session.execute(
        select(DocumentType).where(DocumentType.id == orig.document_type_id)
    )
    doc_type = doc_type_result.scalar_one()
    seq = await get_next_number(session, doc_type.id, fiscal_year)
    document_number = format_document_number(doc_type.code, fiscal_year, seq)

    reversal_header = JournalEntryHeader(
        company_code_id=orig.company_code_id,
        document_type_id=orig.document_type_id,
        document_number=document_number,
        posting_date=posting_date,
        status="POSTED",
        reversal_of_id=orig.id,
    )
    session.add(reversal_header)
    await session.flush()

    items_result = await session.execute(
        select(JournalEntryItem).where(
            JournalEntryItem.header_id == original_header_id
        )
    )
    for orig_item in items_result.scalars().all():
        session.add(
            JournalEntryItem(
                header_id=reversal_header.id,
                gl_account_id=orig_item.gl_account_id,
                debit_amount=orig_item.credit_amount,
                credit_amount=orig_item.debit_amount,
                currency=orig_item.currency,
            )
        )
    await session.flush()

    return reversal_header
