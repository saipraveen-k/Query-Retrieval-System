from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import engine
from app.models.chunk import Base
from app.routes.hackrx import router
from app.routes.webhook import router as webhook_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Query Retrieval System", lifespan=lifespan)
app.include_router(router)
app.include_router(webhook_router)
