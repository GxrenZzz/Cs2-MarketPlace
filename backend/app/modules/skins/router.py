# first endpoint
from fastapi import APIRouter, Depends, Query, status

from app.api.deps import require_role

from .dependencies import get_skin_service
from .schemas import PaginatedSkinRead, Rarity, SkinCreate, SkinRead, SkinUpdate
from .service import SkinService

skins_router = APIRouter()


@skins_router.get("/skins", response_model=PaginatedSkinRead)
def get_all_skins(
    service: SkinService = Depends(get_skin_service),
    weapon: str | None = Query(default=None, max_length=50),
    rarity: Rarity | None = Query(default=None),
    collection: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):

    items, total = service.get_all_skins(
        weapon=weapon,
        rarity=rarity.value if rarity is not None else None,
        collection=collection,
        limit=limit,
        offset=offset,
    )

    return {"items": items, "total": total, "limit": limit, "offset": offset}


@skins_router.get("/skins/{skin_id}", response_model=SkinRead)
def get_skin(skin_id: int, service: SkinService = Depends(get_skin_service)):
    return service.get_skin(skin_id)


@skins_router.post(
    "/skins",
    response_model=SkinRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role("admin"))],
)
def create_skin(skin: SkinCreate, service: SkinService = Depends(get_skin_service)):
    return service.create_skin(skin)


@skins_router.put(
    "/skins/{skin_id}",
    response_model=SkinRead,
    dependencies=[Depends(require_role("admin"))],
)
def update_skin(
    skin_id: int, skin: SkinUpdate, service: SkinService = Depends(get_skin_service)
):
    return service.update_skin(skin_id, skin)


@skins_router.delete(
    "/skins/{skin_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("admin"))],
)
def delete_skin(skin_id: int, service: SkinService = Depends(get_skin_service)):
    service.delete_skin(skin_id)
    return None
