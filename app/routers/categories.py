from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category
from app.schemas import CategoryCreate, CategoryRead

router = APIRouter(prefix="/categories", tags=["Категории"])


@router.post("", response_model=CategoryRead, status_code=201)
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    if data.parent_id is not None and db.get(Category, data.parent_id) is None:
        raise HTTPException(404, "Родительская категория не найдена")

    category = Category(**data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)  # подтягиваем id, который выдала база
    return category


@router.get("", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.id)).all()