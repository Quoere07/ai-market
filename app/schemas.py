from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ---------- Категории ----------
class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    parent_id: int | None = None


class CategoryRead(CategoryCreate):
    model_config = ConfigDict(from_attributes=True)  # разрешает читать из объекта SQLAlchemy
    id: int


# ---------- Товары ----------
class ProductBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0)
    category_id: int | None = None


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    """Все поля необязательные — меняем только то, что прислали."""
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock: int | None = Field(default=None, ge=0)
    category_id: int | None = None


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    
    # ---------- AI ----------
class Attribute(BaseModel):
    name: str
    value: str


class GeneratedCard(BaseModel):
    title: str
    description: str
    attributes: list[Attribute] = []
    category_id: int | None = None
    confidence: float = Field(ge=0, le=1)


class GenerateCardRequest(BaseModel):
    raw_title: str = Field(min_length=3, max_length=500)
    notes: str | None = None  # доп. информация от продавца