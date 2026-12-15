from .schemas import InventoryItemCreate
from .models import InventoryItem
from sqlalchemy.orm import Session


class InventoryItemRepository:

    def __init__(self,session:Session) -> None:
        self.session = session


    def create_inventory_item(self,data: InventoryItemCreate) -> InventoryItem:
        item_data = data.model_dump()

        inventory_item = InventoryItem(**item_data)

        self.session.add(inventory_item)
        self.session.flush()
        self.session.refresh(inventory_item)

        return inventory_item