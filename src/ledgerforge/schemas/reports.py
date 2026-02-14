from pydantic import BaseModel


class TrialBalanceRow(BaseModel):
    account_code: str
    account_name: str
    debit_total: float
    credit_total: float


class TrialBalanceResponse(BaseModel):
    company_code_id: int
    fiscal_year: int
    period_number: int
    rows: list[TrialBalanceRow]


class GLBalanceResponse(BaseModel):
    gl_account_id: int
    debit_total: float
    credit_total: float
    balance: float
