from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ledgerforge.core.db import get_db
from ledgerforge.models import GLAccount
from ledgerforge.schemas.reports import (
    GLBalanceResponse,
    TrialBalanceResponse,
    TrialBalanceRow,
)
from ledgerforge.services.reports import get_gl_balance, get_trial_balance

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/trial-balance", response_model=TrialBalanceResponse)
async def trial_balance(
    company_code_id: int = Query(..., description="Company code ID"),
    fiscal_year: int = Query(..., description="Fiscal year (e.g. 2025)"),
    period_number: int = Query(..., ge=1, le=12, description="Period (1-12)"),
    db: AsyncSession = Depends(get_db),
):
    """Trial balance (試算表)."""
    rows = await get_trial_balance(db, company_code_id, fiscal_year, period_number)
    return TrialBalanceResponse(
        company_code_id=company_code_id,
        fiscal_year=fiscal_year,
        period_number=period_number,
        rows=[TrialBalanceRow(**r) for r in rows],
    )


@router.get("/gl-balance", response_model=GLBalanceResponse)
async def gl_balance(
    company_code_id: int = Query(..., description="Company code ID"),
    account: int = Query(..., description="GL account ID", alias="account"),
    fiscal_year: int = Query(..., description="Fiscal year"),
    period_number: int = Query(..., ge=1, le=12, description="Period (1-12)"),
    db: AsyncSession = Depends(get_db),
):
    """GL balance for a specific account (科目残高)."""
    result = await db.execute(
        select(GLAccount).where(
            GLAccount.id == account,
            GLAccount.company_code_id == company_code_id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=404,
            detail=f"GL account {account} not found for company {company_code_id}",
        )
    data = await get_gl_balance(
        db, company_code_id, account, fiscal_year, period_number
    )
    return GLBalanceResponse(**data)
