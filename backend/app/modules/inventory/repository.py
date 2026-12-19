from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import InventoryItem
from .schemas import InventoryItemCreate


class InventoryItemRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_inventory_item(self, data: InventoryItemCreate) -> InventoryItem:
        item_data = data.model_dump()

        inventory_item = InventoryItem(**item_data)

        self.session.add(inventory_item)
        self.session.flush()
        self.session.refresh(inventory_item)

        return inventory_item

    def get_owned_inventory_item(
        self, item_id: int, owner_id: int
    ) -> InventoryItem | None:

        stmt = (
            select(InventoryItem)
            .where(InventoryItem.owner_id == owner_id)
            .where(InventoryItem.id == item_id)
        )

        response = self.session.execute(stmt).scalar_one_or_none()

        return response

    def get_inventory_by_owner(
        self, owner_id: int, limit: int, offset: int
    ) -> list[InventoryItem]:

        stmt = (
            select(InventoryItem)
            .where(InventoryItem.owner_id == owner_id)
            .order_by(InventoryItem.id.asc())
            .limit(limit)
            .offset(offset)
        )

        response = self.session.scalars(stmt).all()

        return response
