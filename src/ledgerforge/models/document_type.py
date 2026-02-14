from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ledgerforge.core.db import Base


class DocumentType(Base):
    __tablename__ = "document_types"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_code_id: Mapped[int] = mapped_column(ForeignKey("company_codes.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(5), nullable=False)
    description: Mapped[str] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        UniqueConstraint("company_code_id", "code", name="uq_document_type_cc_code"),
    )
