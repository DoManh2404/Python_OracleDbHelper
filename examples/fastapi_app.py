"""Optional example. Run uvicorn examples.fastapi_app:app from the checkout."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .database import configured_helper


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db = configured_helper()
    app.state.db = db
    try:
        await asyncio.to_thread(db.open)
        yield
    finally:
        await asyncio.to_thread(db.close)


app = FastAPI(lifespan=lifespan)


@app.get("/ready")
def ready() -> dict[str, bool]:
    if not app.state.db.health_check().healthy:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"ready": True}
