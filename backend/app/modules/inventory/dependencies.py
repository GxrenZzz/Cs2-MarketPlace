from sqlalchemy.orm import Session
from fastapi import Depends
from app.database import get_db
from .repository import InventoryItemRepository
from .service import InventoryItemService
from app.modules.users.service import UserService
from app.modules.skins.service import SkinService

from app.modules.users.dependencies import get_user_service
from app.modules.skins.dependencies import get_skin_service


def get_inventory_item_service(db : Session = Depends(get_db),
  user_service : UserService = Depends(get_user_service),
  skin_service : SkinService = Depends(get_skin_service)) -> InventoryItemService:
  repository = InventoryItemRepository(db)
  return InventoryItemService(repository,user_service,skin_service)