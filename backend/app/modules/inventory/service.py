from app.modules.users.service import UserService
from app.modules.skins.service import SkinService
from .repository import InventoryItemRepository
from .schemas import InventoryItemCreate
from .models import InventoryItem
from app.core.errors import InvalidFloatValueError
from decimal import Decimal

class InventoryItemService:
  def __init__(self,repository:InventoryItemRepository , user_service : UserService , skin_service : SkinService ) -> None:
    self.repository = repository
    self.user_service = user_service
    self.skin_service = skin_service

  def create_inventory_item(self,
    data : InventoryItemCreate) -> InventoryItem:

    user_id = data.owner_id

    skin_id = data.skin_id

    float_value = Decimal(str(data.float_value))

    self.user_service.get_user_by_id(user_id)

    skin = self.skin_service.get_skin(skin_id)

    if float_value < skin.min_float or float_value > skin.max_float :
      raise InvalidFloatValueError()

    inventory_item = self.repository.create_inventory_item(data)

    return inventory_item
