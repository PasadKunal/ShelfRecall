"""Sign-in and saved lists. Only the website can call these, and it needs SITE_KEY.

Someone else's list gives the same answer as one that doesn't exist.
"""

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from . import accounts, watchlists
from .deps import NOTICE, Connection, Item, Source, Sources, require_site_key
from .limits import RateLimiter
from .matcher import Answer

MAX_SAVED_ITEMS = 1000

router = APIRouter(dependencies=[Depends(require_site_key)])

links_per_visitor = RateLimiter(5, seconds=600)
# Saving checks every new item, which is the slowest thing the API does.
saves_per_user = RateLimiter(5, seconds=60)


def _printable(text: str) -> str:
    # Postgres can't store a null character, or half of an emoji.
    text = text.replace("\x00", "").encode("utf-8", "ignore").decode().strip()
    if not text:
        raise ValueError("Nothing readable was typed")
    return text


SavedText = Annotated[Item, AfterValidator(_printable)]
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
    AfterValidator(_printable),
]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        # Leaves out anything that could turn one address into several.
        pattern=r"^[^@\s\x00-\x1f<>,;:\"()\[\]\\]+@[^@\s\x00-\x1f<>,;:\"()\[\]\\]+\.[a-zA-Z0-9-]{2,}$",
    ),
]
Token = Annotated[str, StringConstraints(max_length=200)]


class LinkRequest(BaseModel):
    email: Email


class TokenBody(BaseModel):
    token: Token


class StopRequest(BaseModel):
    token: UUID


class ListRequest(BaseModel):
    name: Name
    items: list[SavedText] = Field(min_length=1, max_length=MAX_SAVED_ITEMS)
    alerts: bool = False


class SeenRequest(BaseModel):
    matches: list[int] = Field(max_length=100_000)


class Created(BaseModel):
    id: UUID


class ListSummary(BaseModel):
    id: UUID
    name: str
    alerts: bool
    checked_at: datetime
    items: int
    likely: int
    matched: int
    unclear: int
    new: int


class Account(BaseModel):
    email: str
    lists: list[ListSummary]


class SavedMatch(BaseModel):
    id: int
    answer: Answer
    new: bool
    recall_number: str
    title: str
    url: str
    recall_date: date
    reasons: list[str]


class SavedResult(BaseModel):
    item: str
    answer: Answer
    note: str
    matches: list[SavedMatch]


class SavedList(BaseModel):
    id: UUID
    name: str
    alerts: bool
    checked_at: datetime
    results: list[SavedResult]
    sources: list[Source]
    notice: str = NOTICE


class User(BaseModel):
    id: UUID
    email: str


def signed_in(
    connection: Connection, x_session: Annotated[str, Header()] = ""
) -> User:
    user = accounts.find_user(connection, x_session)
    if user is None:
        raise HTTPException(401, "Sign in first.")
    return User(id=user[0], email=user[1])


SignedIn = Annotated[User, Depends(signed_in, scope="function")]


def limit_saves(user: SignedIn) -> None:
    if not saves_per_user.allow(str(user.id)):
        raise HTTPException(429, "Too many saves. Wait a minute and try again.")


LIST_NOT_FOUND = HTTPException(404, "No such list.")


@router.post("/sign-in-links", status_code=201)
def create_sign_in_link(
    body: LinkRequest, connection: Connection, x_visitor: Annotated[str, Header()] = ""
) -> TokenBody:
    """Make a link for the website to email. It must never be shown on a page."""
    if not links_per_visitor.allow(x_visitor or "unknown"):
        raise HTTPException(429, "Too many sign-in links.")
    try:
        return TokenBody(token=accounts.create_link(connection, body.email))
    except accounts.TooManyLinks:
        raise HTTPException(429, "Too many sign-in links.") from None


@router.post("/sessions", status_code=201)
def sign_in(body: TokenBody, connection: Connection) -> TokenBody:
    session = accounts.use_link(connection, body.token)
    if session is None:
        raise HTTPException(401, "This link has expired or was already used.")
    return TokenBody(token=session)


@router.delete("/sessions", status_code=204)
def sign_out(connection: Connection, x_session: Annotated[str, Header()] = "") -> None:
    accounts.end_session(connection, x_session)


@router.get("/account")
def get_account(user: SignedIn, connection: Connection) -> Account:
    return Account(email=user.email, lists=watchlists.get_lists(connection, user.id))


@router.delete("/account", status_code=204)
def delete_account(user: SignedIn, connection: Connection) -> None:
    accounts.delete_user(connection, user.id, user.email)


@router.post("/stop-alerts", status_code=204)
def stop_alerts(body: StopRequest, connection: Connection) -> None:
    """From the link in an alert email. It works without signing in."""
    if not watchlists.stop_alerts(connection, body.token):
        raise HTTPException(404, "No such link.")


@router.post("/lists", status_code=201, dependencies=[Depends(limit_saves)])
def create_list(
    body: ListRequest, user: SignedIn, connection: Connection, sources: Sources
) -> Created:
    try:
        return Created(
            id=watchlists.create_list(connection, user.id, body.name, body.items, body.alerts)
        )
    except watchlists.TooManyLists:
        raise HTTPException(409, f"You can save {watchlists.MAX_LISTS} lists.") from None


@router.get("/lists/{list_id}")
def get_list(
    list_id: UUID, user: SignedIn, connection: Connection, sources: Sources
) -> SavedList:
    found = watchlists.get_list(connection, user.id, list_id)
    if found is None:
        raise LIST_NOT_FOUND
    return SavedList(**found, sources=sources)


@router.put("/lists/{list_id}", status_code=204, dependencies=[Depends(limit_saves)])
def update_list(
    list_id: UUID, body: ListRequest, user: SignedIn, connection: Connection, sources: Sources
) -> None:
    if not watchlists.update_list(
        connection, user.id, list_id, body.name, body.items, body.alerts
    ):
        raise LIST_NOT_FOUND


@router.delete("/lists/{list_id}", status_code=204)
def delete_list(list_id: UUID, user: SignedIn, connection: Connection) -> None:
    if not watchlists.delete_list(connection, user.id, list_id):
        raise LIST_NOT_FOUND


@router.post("/lists/{list_id}/seen", status_code=204)
def mark_seen(
    list_id: UUID, body: SeenRequest, user: SignedIn, connection: Connection
) -> None:
    watchlists.mark_seen(connection, user.id, list_id, body.matches)
