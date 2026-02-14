from datetime import date
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ledgerforge.core.db import Base


class JournalEntryHeader(Base):
    __tablename__ = "journal_entry_headers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_code_id: Mapped[int] = mapped_column(ForeignKey("company_codes.id"), nullable=False)
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"), nullable=False)
    document_number: Mapped[str] = mapped_column(String(20), nullable=False)
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="POSTED", nullable=False)
    reversal_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("journal_entry_headers.id"), nullable=True
    )

    items: Mapped[list["JournalEntryItem"]] = relationship(
        "JournalEntryItem", back_populates="header"
    )


class JournalEntryItem(Base):
    __tablename__ = "journal_entry_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    header_id: Mapped[int] = mapped_column(ForeignKey("journal_entry_headers.id"), nullable=False)
    gl_account_id: Mapped[int] = mapped_column(ForeignKey("gl_accounts.id"), nullable=False)
    debit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0, nullable=False)
    credit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="JPY", nullable=False)

    header: Mapped["JournalEntryHeader"] = relationship(
        "JournalEntryHeader", back_populates="items"
    )
