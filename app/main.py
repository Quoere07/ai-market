from app.routers import categories, products
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app import models 
from app.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="AI Market", lifespan=lifespan)
app.include_router(categories.router)
app.include_router(products.router)


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "db": "connected"}