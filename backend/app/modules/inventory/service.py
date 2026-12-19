from decimal import Decimal

from app.core.errors import InvalidFloatValueError, InventoryItemNotFoundError
from app.modules.skins.service import SkinService
from app.modules.users.service import UserService

from .models import InventoryItem
from .repository import InventoryItemRepository
from .schemas import InventoryItemCreate


class InventoryItemService:
    def __init__(
        self,
        repository: InventoryItemRepository,
        user_service: UserService,
        skin_service: SkinService,
    ) -> None:
        self.repository = repository
        self.user_service = user_service
        self.skin_service = skin_service

    def create_inventory_item(self, data: InventoryItemCreate) -> InventoryItem:

        skin_id = data.skin_id

        float_value = Decimal(str(data.float_value))

        self.user_service.get_user_by_id(data.owner_id)

        skin = self.skin_service.get_skin(skin_id)

        if float_value < skin["min_float"] or float_value > skin["max_float"]:
            raise InvalidFloatValueError()

        inventory_item = self.repository.create_inventory_item(data)

        return inventory_item

    def get_owned_inventory_item(self, item_id: int, owner_id: int) -> InventoryItem:

        item = self.repository.get_owned_inventory_item(item_id, owner_id)

        if item is None:
            raise InventoryItemNotFoundError()

        return item

    def get_inventory_by_owner(
        self, owner_id: int, limit: int, offset: int
    ) -> list[InventoryItem]:

        items = self.repository.get_inventory_by_owner(owner_id, limit, offset)

        return items
