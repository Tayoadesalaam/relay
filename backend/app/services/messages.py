"""Saving and loading chat messages."""
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models import Message


def save_message(db: Session, sender: str, recipient: str | None, text: str, created_at: datetime) -> Message:
    message = Message(sender=sender, recipient=recipient, text=text, created_at=created_at)
    db.add(message)
    db.commit()
    return message


def list_messages(db: Session, me: str, peer: str | None, limit: int) -> list[Message]:
    """Newest `limit` messages, oldest first. peer=None means the group chat."""
    if peer is None:
        condition = Message.recipient.is_(None)
    else:
        a, b = me.lower(), peer.lower()
        sender, recipient = func.lower(Message.sender), func.lower(Message.recipient)
        condition = or_(
            and_(sender == a, recipient == b),
            and_(sender == b, recipient == a),
        )
    rows = db.scalars(select(Message).where(condition).order_by(Message.id.desc()).limit(limit))
    return list(reversed(rows.all()))
