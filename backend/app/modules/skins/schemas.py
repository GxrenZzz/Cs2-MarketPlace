from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Rarity(str, Enum):
    CONSUMER = "Consumer"
    INDUSTRIAL = "Industrial"
    MIL_SPEC = "Mil-Spec"
    RESTRICTED = "Restricted"
    CLASSIFIED = "Classified"
    COVERT = "Covert"


class SkinCreate(BaseModel):
    name: str
    weapon: str
    rarity: Rarity
    min_float: float = Field(ge=0, le=1)
    max_float: float = Field(ge=0, le=1)
    price: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_float(self):
        if self.min_float > self.max_float:
            raise ValueError("Min Value cant exceed Max Value")
        return self

    collection: str | None = Field(default=None, max_length=100)


class SkinRead(BaseModel):
    name: str
    weapon: str
    id: int
    rarity: Rarity
    min_float: float
    max_float: float
    price: float
    collection: str | None


class PaginatedSkinRead(BaseModel):
    items: list[SkinRead]

    total: int = Field(ge=0)

    limit: int = Field(ge=1, le=100)

    offset: int = Field(ge=0)


class SkinUpdate(SkinCreate):
    pass
