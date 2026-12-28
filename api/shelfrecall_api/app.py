"""The web API. Run it with: uvicorn shelfrecall_api.app:app --reload

Checked lists stay in memory. They are only saved when a signed-in person asks for
it, and never written to the log.
"""

import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import BaseModel, ConfigDict, Field

from . import saved
from .check import LOCAL_DATABASE
from .deps import Connection, Item, Source, Sources, check_site_key
from .limits import RateLimiter
from .matcher import Answer, check_item

MAX_ITEMS = 200
CHECKS_PER_MINUTE = 10

NOTICE = (
    "No match found does not mean a product is safe. It means we found nothing in "
    "the sources listed here. Always read the official notice."
)


class CheckRequest(BaseModel):
    items: list[Item] = Field(min_length=1, max_length=MAX_ITEMS)


class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    answer: Answer
    recall_number: str
    title: str
    url: str
    recall_date: date
    reasons: list[str]


class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item: str
    answer: Answer
    note: str
    matches: list[MatchOut]


class CheckResponse(BaseModel):
    results: list[ResultOut]
    sources: list[Source]
    notice: str = NOTICE


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = ConnectionPool(
        os.environ.get("DATABASE_URL") or LOCAL_DATABASE,
        min_size=0,
        max_size=5,
        timeout=10,
        open=False,
        # A hosted database closes connections when it goes to sleep.
        check=ConnectionPool.check_connection,
    )
    with pool:
        app.state.pool = pool
        yield


app = FastAPI(title="ShelfRecall API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(saved.router)


@app.exception_handler(PoolTimeout)
@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": "The recall database is unavailable."}, 503)


limiter = RateLimiter(CHECKS_PER_MINUTE, seconds=60)


def limit_visitor(
    request: Request,
    has_key: Annotated[bool, Depends(check_site_key)],
    x_visitor: Annotated[str, Header()] = "",
) -> None:
    """Only let our website in, and slow down anyone sending too many lists.

    Every request comes from the website's server, so it passes on the visitor's
    address. That is only believed alongside the key. Without SITE_KEY, as in
    local development, anyone can connect.
    """
    visitor = request.client.host if request.client else "unknown"
    if has_key:
        visitor = x_visitor or visitor
    if not limiter.allow(visitor):
        raise HTTPException(429, "Too many lists. Wait a minute and try again.")


@app.get("/health")
def health() -> dict[str, str]:
    """Says the server is up. It leaves the database alone, so that can sleep."""
    return {"status": "ok"}


@app.get("/sources")
def list_sources(sources: Sources) -> list[Source]:
    """Which agencies are covered, and when each was last updated."""
    return sources


@app.post("/check", dependencies=[Depends(limit_visitor)])
def check_list(
    body: CheckRequest, connection: Connection, sources: Sources
) -> CheckResponse:
    """Check up to 200 items against the recalls."""
    results = [
        ResultOut.model_validate(check_item(connection, item)) for item in body.items
    ]
    return CheckResponse(results=results, sources=sources)
