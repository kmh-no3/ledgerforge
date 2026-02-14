from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ledgerforge.core.db import Base


class GLAccount(Base):
    __tablename__ = "gl_accounts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_code_id: Mapped[int] = mapped_column(ForeignKey("company_codes.id"), nullable=False)
    account_code: Mapped[str] = mapped_column(String(10), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    account_type: Mapped[str] = mapped_column(String(5), nullable=False)  # BS or PL
    open_item_managed: Mapped[bool] = mapped_column(default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint("company_code_id", "account_code", name="uq_gl_account_cc_code"),
    )
