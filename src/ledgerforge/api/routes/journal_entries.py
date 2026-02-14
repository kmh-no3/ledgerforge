from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ledgerforge.core.db import get_db
from ledgerforge.models import JournalEntryHeader, JournalEntryItem
from ledgerforge.schemas.journal_entry import (
    JournalEntryCreate,
    JournalEntryResponse,
    JournalEntryItemResponse,
    ReverseRequest,
)
from ledgerforge.services.journal_entry import (
    JournalEntryError,
    post_journal_entry,
    reverse_journal_entry,
)

router = APIRouter(prefix="/journal-entries", tags=["journal-entries"])


@router.post("", response_model=JournalEntryResponse)
async def create_journal_entry(
    body: JournalEntryCreate,
    db: AsyncSession = Depends(get_db),
):
    """Post a journal entry (仕訳転記)."""
    try:
        items = [
            {
                "gl_account_id": it.gl_account_id,
                "debit_amount": it.debit_amount,
                "credit_amount": it.credit_amount,
                "currency": it.currency,
            }
            for it in body.items
        ]
        header = await post_journal_entry(
            db,
            company_code_id=body.company_code_id,
            document_type_code=body.document_type_code,
            posting_date=body.posting_date,
            items=items,
        )
        result = await db.execute(
            select(JournalEntryHeader)
            .where(JournalEntryHeader.id == header.id)
            .options(selectinload(JournalEntryHeader.items))
        )
        header = result.scalar_one()
        return JournalEntryResponse(
            id=header.id,
            company_code_id=header.company_code_id,
            document_type_id=header.document_type_id,
            document_number=header.document_number,
            posting_date=header.posting_date,
            status=header.status,
            reversal_of_id=header.reversal_of_id,
            items=[
                JournalEntryItemResponse(
                    id=it.id,
                    gl_account_id=it.gl_account_id,
                    debit_amount=float(it.debit_amount),
                    credit_amount=float(it.credit_amount),
                    currency=it.currency,
                )
                for it in header.items
            ],
        )
    except JournalEntryError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/{entry_id}", response_model=JournalEntryResponse)
async def get_journal_entry(
    entry_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a journal entry by ID (伝票照会)."""
    result = await db.execute(
        select(JournalEntryHeader)
        .where(JournalEntryHeader.id == entry_id)
        .options(selectinload(JournalEntryHeader.items))
    )
    header = result.scalar_one_or_none()
    if header is None:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return JournalEntryResponse(
        id=header.id,
        company_code_id=header.company_code_id,
        document_type_id=header.document_type_id,
        document_number=header.document_number,
        posting_date=header.posting_date,
        status=header.status,
        reversal_of_id=header.reversal_of_id,
        items=[
            JournalEntryItemResponse(
                id=it.id,
                gl_account_id=it.gl_account_id,
                debit_amount=float(it.debit_amount),
                credit_amount=float(it.credit_amount),
                currency=it.currency,
            )
            for it in header.items
        ],
    )


@router.post("/{entry_id}/reverse", response_model=JournalEntryResponse)
async def reverse_entry(
    entry_id: int,
    body: ReverseRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reverse a journal entry (取消)."""
    try:
        header = await reverse_journal_entry(
            db,
            original_header_id=entry_id,
            posting_date=body.posting_date,
        )
        result = await db.execute(
            select(JournalEntryHeader)
            .where(JournalEntryHeader.id == header.id)
            .options(selectinload(JournalEntryHeader.items))
        )
        header = result.scalar_one()
        return JournalEntryResponse(
            id=header.id,
            company_code_id=header.company_code_id,
            document_type_id=header.document_type_id,
            document_number=header.document_number,
            posting_date=header.posting_date,
            status=header.status,
            reversal_of_id=header.reversal_of_id,
            items=[
                JournalEntryItemResponse(
                    id=it.id,
                    gl_account_id=it.gl_account_id,
                    debit_amount=float(it.debit_amount),
                    credit_amount=float(it.credit_amount),
                    currency=it.currency,
                )
                for it in header.items
            ],
        )
    except JournalEntryError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
