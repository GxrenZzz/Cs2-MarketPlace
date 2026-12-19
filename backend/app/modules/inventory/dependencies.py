from sqlalchemy.orm import Session
from fastapi import Depends
from app.database import get_db
from .repository import InventoryItemRepository
from .service import InventoryItemService
from app.modules.users.service import UserService
from app.modules.skins.service import SkinService
from app.api.deps import get_current_user ,User
from app.modules.users.dependencies import get_user_service
from app.modules.skins.dependencies import get_skin_service
from .models import InventoryItem


def get_inventory_item_service(db : Session = Depends(get_db),
  user_service : UserService = Depends(get_user_service),
  skin_service : SkinService = Depends(get_skin_service)) -> InventoryItemService:
  repository = InventoryItemRepository(db)
  return InventoryItemService(repository,user_service,skin_service)

def get_owned_inventory_item(item_id:int,
  current_user: User = Depends(get_current_user),inventory_service :InventoryItemService = Depends(get_inventory_item_service)) -> InventoryItem :

  owner_id = current_user.id

  item = inventory_service.get_owned_inventory_item(item_id,owner_id)

  return item

  
  

  


  

    