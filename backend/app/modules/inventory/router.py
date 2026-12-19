from fastapi import APIRouter , Depends , status , Query
from .schemas import InventoryItemRead , InventoryItemCreate
from app.api.deps import User,get_current_user
from .service import InventoryItemService
from .models import InventoryItem
from .dependencies import get_inventory_item_service , get_owned_inventory_item
from app.api.deps import require_role
from app.database import get_db 
from sqlalchemy.orm import Session


inventory_router = APIRouter()


@inventory_router.get("/me/inventory",response_model=list[InventoryItemRead],status_code=status.HTTP_200_OK)
def get_my_inventory(
  owner : User = Depends(get_current_user),
  limit : int =  Query(default=20,ge=1,le=100),
  offset : int =  Query(default=0,ge=0) ,
  service : InventoryItemService = Depends(get_inventory_item_service) 
  ) -> list[InventoryItem]:

  owner_id = owner.id

  return service.get_inventory_by_owner(owner_id,limit,offset)

@inventory_router.get("/me/inventory/{item_id}",response_model=InventoryItemRead,status_code=status.HTTP_200_OK)
def get_my_inventory_item(
  inventory_item : InventoryItem = Depends(get_owned_inventory_item)
)-> InventoryItem:
  return inventory_item

@inventory_router.post(
    "/admin/inventory-items",
    response_model=InventoryItemRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("admin"))]
    )
def create_inventory_item(
  data : InventoryItemCreate,
  db : Session = Depends(get_db),
  inventory_item_service : InventoryItemService = Depends(get_inventory_item_service),
) -> InventoryItem:

  try:
    item = inventory_item_service.create_inventory_item(data)
    
    db.commit() 

    return item

  except Exception:
    db.rollback()
    raise

