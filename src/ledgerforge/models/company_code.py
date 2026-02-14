from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ledgerforge.core.db import Base


class CompanyCode(Base):
    __tablename__ = "company_codes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="JPY", nullable=False)
    fiscal_year_variant_id: Mapped[int] = mapped_column(
        ForeignKey("fiscal_year_variants.id"), nullable=False
    )
