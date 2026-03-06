from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from datetime import datetime, timedelta
from typing import Optional
import uuid
from .models import ConversationSession, SessionMessage, WhatsAppMessageRaw
from .database import SessionLocal

import os

# read inactivity window from environment with default 30 minutes
INACTIVITY_GAP_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))

def get_or_create_session(db: Session, chat_id: str, chat_type: str, message_timestamp: datetime) -> ConversationSession:
    """
    Get the active session for a chat or create a new one if needed.
    A new session is created if:
    - No existing session for the chat
    - The message is from a new day
    - There's an inactivity gap greater than SESSION_TIMEOUT_MINUTES
    """
    # Find the most recent session for this chat
    last_session = db.query(ConversationSession).filter(
        ConversationSession.chat_id == chat_id
    ).order_by(ConversationSession.session_end.desc()).first()

    if last_session:
        # Check if we need a new session
        time_diff = message_timestamp - last_session.session_end
        is_new_day = message_timestamp.date() != last_session.session_end.date()
        is_inactive = time_diff > timedelta(minutes=INACTIVITY_GAP_MINUTES)

        if is_new_day or is_inactive:
            # Create new session
            new_session = ConversationSession(
                chat_id=chat_id,
                chat_type=chat_type,
                session_start=message_timestamp,
                session_end=message_timestamp,
                message_count=1
            )
            db.add(new_session)
            db.flush()  # Get the session_id
            return new_session
        else:
            # Update existing session
            last_session.session_end = message_timestamp
            last_session.message_count += 1
            return last_session
    else:
        # First session for this chat
        new_session = ConversationSession(
            chat_id=chat_id,
            chat_type=chat_type,
            session_start=message_timestamp,
            session_end=message_timestamp,
            message_count=1
        )
        db.add(new_session)
        db.flush()
        return new_session

def add_message_to_session(db: Session, session: ConversationSession, message: WhatsAppMessageRaw):
    """
    Add a message to a session.
    """
    session_message = SessionMessage(
        session_id=session.session_id,
        raw_message_id=message.id
    )
    db.add(session_message)

def get_session_messages(db: Session, session_id: uuid.UUID) -> list[WhatsAppMessageRaw]:
    """
    Get all messages for a session, ordered by timestamp.
    """
    return db.query(WhatsAppMessageRaw).join(SessionMessage).filter(
        SessionMessage.session_id == session_id
    ).order_by(WhatsAppMessageRaw.received_at).all()