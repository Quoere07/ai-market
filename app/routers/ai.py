import logging
import time
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from app.config import settings
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.card_generator import generate_card
from app.ai.llm import LLMError
from app.database import get_db
from app.schemas import GenerateCardRequest, GeneratedCard

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/generate-card", response_model=GeneratedCard)
def generate_card_endpoint(data: GenerateCardRequest, db: Session = Depends(get_db)):
    try:
        return generate_card(db, data.raw_title, data.notes)
    except LLMError as e:
        raise HTTPException(502, str(e))

logger = logging.getLogger("llm")
client = OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    pass


def _strip_code_fences(text: str) -> str:
    """Некоторые модели оборачивают JSON в ```json ... ``` — убираем."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rsplit("```", 1)[0]
    return text.strip()


def complete_json(
    system: str,
    user: str,
    schema: type[T],
    temperature: float = 0.3,
    max_retries: int = 2,
) -> T:
    """Просит модель вернуть JSON и проверяет его Pydantic-схемой.
    Если JSON кривой — показывает модели ошибку и просит исправить."""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]

    for attempt in range(max_retries + 1):
        started = time.perf_counter()
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        elapsed = time.perf_counter() - started

        usage = response.usage
        logger.info(
            "LLM model=%s attempt=%d tokens_in=%s tokens_out=%s time=%.1fs",
            settings.llm_model, attempt + 1,
            usage.prompt_tokens if usage else "?",
            usage.completion_tokens if usage else "?",
            elapsed,
        )

        raw = _strip_code_fences(response.choices[0].message.content or "")
        try:
            return schema.model_validate_json(raw)
        except ValidationError as e:
            logger.warning("Невалидный JSON (попытка %d): %s", attempt + 1, e)
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": f"Ответ не прошёл проверку:\n{e}\nВерни исправленный JSON.",
            })

    raise LLMError("Модель не вернула корректный JSON")