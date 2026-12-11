from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(200))
    plan: Mapped[str] = mapped_column(String(32))
    region: Mapped[str] = mapped_column(String(8))
    account_status: Mapped[str] = mapped_column(String(32))
    source_system: Mapped[str] = mapped_column(String(64), default="")
