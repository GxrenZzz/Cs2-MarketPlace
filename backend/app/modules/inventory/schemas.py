from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InventoryItemCreate(BaseModel):
    owner_id: int = Field(gt=0)

    skin_id: int = Field(gt=0)

    float_value: float = Field(ge=0, le=1, allow_inf_nan=False)

    pattern_seed: int


class InventoryItemRead(InventoryItemCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)

    acquired_at: datetime
