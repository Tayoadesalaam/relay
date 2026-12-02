"""Saved message history for the web app."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.chat.protocol import message_frame
from app.database import get_db
from app.models import User
from app.services import messages
from app.timeutil import to_iso

router = APIRouter(prefix="/api", tags=["messages"])


@router.get("/messages")
def history(
    peer: str | None = Query(None, description="Username for a direct chat. Leave out for the group chat."),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    rows = messages.list_messages(db, user.username, peer, limit)
    return [message_frame(m.sender, m.text, to_iso(m.created_at), m.recipient) for m in rows]
