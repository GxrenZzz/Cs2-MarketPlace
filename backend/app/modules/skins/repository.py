from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import DuplicateSkinError, SkinInUseError

from .models import Skin
from .schemas import SkinCreate, SkinUpdate


class InMemorySkinRepository:
    def __init__(self):
        self.skins = []

    def get_all(self):
        return self.skins.copy()  # protecting repository List Structure

    def create_skin(self, skin: SkinCreate):
        skin_data = skin.model_dump()

        new_id = max((item["id"] for item in self.skins), default=0) + 1

        skin_data["id"] = new_id

        self.skins.append(skin_data)

        return skin_data

    def get_skin_by_id(self, skin_id):

        return next((skin for skin in self.skins if skin["id"] == skin_id), None)

    def update_skin(self, skin_id, skin: SkinUpdate):
        # check whether that skin exist
        exisiting_skin = next(
            (skin for skin in self.skins if skin["id"] == skin_id), None
        )
        if exisiting_skin is None:
            return None

        updated_data = skin.model_dump()

        exisiting_skin.update(updated_data)

        return exisiting_skin

    def delete_skin(self, skin_id):
        skin = next((skin for skin in self.skins if skin["id"] == skin_id), None)

        if skin is None:
            return None

        self.skins.remove(skin)

        return skin


class SqlAlchemySkinRepository:
    def __init__(self, session: Session):
        self.session = session

    def _to_dict(self, skin: Skin) -> dict:
        return {
            "id": skin.id,
            "name": skin.name,
            "price": skin.price,
            "weapon": skin.weapon,
            "rarity": skin.rarity,
            "min_float": skin.min_float,
            "max_float": skin.max_float,
            "collection": skin.collection,
        }

    def get_skin_by_id(self, skin_id: int):
        skin = self.session.get(Skin, skin_id)

        if skin is None:
            return None

        return self._to_dict(skin)

    def get_all(
        self,
        weapon: str | None = None,
        rarity: str | None = None,
        collection: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict], int]:

        filters_list = []

        if weapon is not None:
            filters_list.append(Skin.weapon == weapon)

        if rarity is not None:
            filters_list.append(Skin.rarity == rarity)

        if collection is not None:
            filters_list.append(Skin.collection == collection)

        count_stmt = select(func.count()).select_from(Skin).where(*filters_list)

        total_count = self.session.execute(count_stmt).scalar_one()

        stmt = (
            select(Skin)
            .where(*filters_list)
            .order_by(Skin.id)
            .limit(limit)
            .offset(offset)
        )

        result = self.session.scalars(stmt).all()

        dict_instances = [self._to_dict(item) for item in result]

        return (dict_instances, total_count)

    def create_skin(self, skin: SkinCreate) -> dict:
        data = skin.model_dump(mode="json")

        db_skin = Skin(**data)

        try:
            self.session.add(db_skin)

            self.session.commit()

        except IntegrityError as exc:
            self.session.rollback()

            if exc.orig.diag.constraint_name == "uq_skin_name_weapon":
                raise DuplicateSkinError() from exc

            raise

        self.session.refresh(db_skin)

        return self._to_dict(db_skin)

    def update_skin(self, skin_id: int, skin: SkinUpdate) -> dict | None:

        db_skin = self.session.get(Skin, skin_id)

        if db_skin is None:
            return None

        data = skin.model_dump(mode="json")

        for key, value in data.items():
            setattr(db_skin, key, value)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            if exc.orig.diag.constraint_name == "uq_skin_name_weapon":
                raise DuplicateSkinError() from exc

            raise

        self.session.refresh(db_skin)

        return self._to_dict(db_skin)

    def delete_skin(self, skin_id: int) -> dict | None:

        db_skin = self.session.get(Skin, skin_id)

        if db_skin is None:
            return None

        dict_repr = self._to_dict(db_skin)

        try:
            self.session.delete(db_skin)

            self.session.commit()

        except IntegrityError as exc:
            self.session.rollback()

            if exc.orig.sqlstate == "23503":
                raise SkinInUseError() from exc

            raise

        return dict_repr
