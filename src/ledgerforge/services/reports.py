"""Report services: trial balance, GL balance."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.models import GLAccount, JournalEntryHeader, JournalEntryItem


async def get_trial_balance(
    session: AsyncSession,
    company_code_id: int,
    fiscal_year: int,
    period_number: int,
) -> list[dict]:
    """
    Trial balance: sum of debits and credits per GL account
    for postings up to and including the given period.
    """
    subq = (
        select(
            JournalEntryItem.gl_account_id,
            func.sum(JournalEntryItem.debit_amount).label("debit_total"),
            func.sum(JournalEntryItem.credit_amount).label("credit_total"),
        )
        .join(JournalEntryHeader, JournalEntryItem.header_id == JournalEntryHeader.id)
        .where(
            JournalEntryHeader.company_code_id == company_code_id,
            JournalEntryHeader.status == "POSTED",
            func.extract("year", JournalEntryHeader.posting_date) == fiscal_year,
            func.extract("month", JournalEntryHeader.posting_date) <= period_number,
        )
    )
    subq = subq.group_by(JournalEntryItem.gl_account_id).subquery()

    result = await session.execute(
        select(GLAccount, subq.c.debit_total, subq.c.credit_total)
        .join(subq, GLAccount.id == subq.c.gl_account_id)
        .where(GLAccount.company_code_id == company_code_id)
        .order_by(GLAccount.account_code)
    )
    rows = result.all()
    return [
        {
            "account_code": ga.account_code,
            "account_name": ga.name,
            "debit_total": float(d or 0),
            "credit_total": float(c or 0),
        }
        for ga, d, c in rows
    ]


async def get_gl_balance(
    session: AsyncSession,
    company_code_id: int,
    gl_account_id: int,
    fiscal_year: int,
    period_number: int,
) -> dict:
    """
    GL balance for a specific account: debit and credit totals.
    """
    result = await session.execute(
        select(
            func.sum(JournalEntryItem.debit_amount).label("debit_total"),
            func.sum(JournalEntryItem.credit_amount).label("credit_total"),
        )
        .join(JournalEntryHeader, JournalEntryItem.header_id == JournalEntryHeader.id)
        .where(
            JournalEntryItem.gl_account_id == gl_account_id,
            JournalEntryHeader.company_code_id == company_code_id,
            JournalEntryHeader.status == "POSTED",
            func.extract("year", JournalEntryHeader.posting_date) == fiscal_year,
            func.extract("month", JournalEntryHeader.posting_date) <= period_number,
        )
    )
    row = result.one()
    return {
        "gl_account_id": gl_account_id,
        "debit_total": float(row.debit_total or 0),
        "credit_total": float(row.credit_total or 0),
        "balance": float((row.debit_total or 0) - (row.credit_total or 0)),
    }
