from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ledgerforge.core.db import Base


class NumberRange(Base):
    __tablename__ = "number_ranges"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_type_id: Mapped[int] = mapped_column(ForeignKey("document_types.id"), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    current_number: Mapped[int] = mapped_column(default=0, nullable=False)

    __table_args__ = (
        UniqueConstraint("document_type_id", "fiscal_year", name="uq_number_range_doc_fy"),
    )
