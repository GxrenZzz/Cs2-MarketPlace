from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    __table_args__ = (
        CheckConstraint("float_value BETWEEN 0 AND 1", name="ck_inventory_float_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    skin_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skins.id"), nullable=False, index=True
    )

    float_value: Mapped[float] = mapped_column(Float, nullable=False)

    pattern_seed: Mapped[int] = mapped_column(Integer, nullable=False)

    acquired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
