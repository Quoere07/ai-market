from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.llm import complete_json
from app.models import Category
from app.schemas import GeneratedCard

PROMPT = (Path(__file__).parent / "prompts" / "card_generator.txt").read_text(encoding="utf-8")


def _category_paths(db: Session) -> dict[int, str]:
    """{2: 'Электроника > Смартфоны', ...} — полный путь, чтобы модели было понятнее."""
    categories = db.scalars(select(Category)).all()
    by_id = {c.id: c for c in categories}

    def path(cat: Category) -> str:
        parts = []
        while cat is not None:
            parts.append(cat.name)
            cat = by_id.get(cat.parent_id)
        return " > ".join(reversed(parts))

    return {c.id: path(c) for c in categories}


def generate_card(db: Session, raw_title: str, notes: str | None = None) -> GeneratedCard:
    categories = _category_paths(db)
    categories_text = "\n".join(f"{cid}: {p}" for cid, p in categories.items()) or "(категорий нет)"

    user_message = f"Категории:\n{categories_text}\n\nТовар: {raw_title}"
    if notes:
        user_message += f"\nДополнительно от продавца: {notes}"

    card = complete_json(PROMPT, user_message, GeneratedCard)

    # Защита: модель могла выдумать несуществующий id
    if card.category_id not in categories:
        card.category_id = None

    return card