from datetime import date

from pydantic import BaseModel, Field


class JournalEntryItemCreate(BaseModel):
    gl_account_id: int
    debit_amount: float = Field(ge=0, default=0)
    credit_amount: float = Field(ge=0, default=0)
    currency: str = "JPY"


class JournalEntryCreate(BaseModel):
    company_code_id: int
    document_type_code: str = "SA"
    posting_date: date
    items: list[JournalEntryItemCreate]


class JournalEntryItemResponse(BaseModel):
    id: int
    gl_account_id: int
    debit_amount: float
    credit_amount: float
    currency: str


class JournalEntryResponse(BaseModel):
    id: int
    company_code_id: int
    document_type_id: int
    document_number: str
    posting_date: date
    status: str
    reversal_of_id: int | None
    items: list[JournalEntryItemResponse]


class ReverseRequest(BaseModel):
    posting_date: date
