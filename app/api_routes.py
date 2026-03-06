from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from .database import get_db
from .models import ConversationSession, WhatsAppMessageRaw, AISessionExtract
from .schemas import (
    ConversationSessionResponse,
    WhatsAppMessageRawResponse,
    AISessionExtractResponse,
    SessionWithMessagesResponse
)
from .session_manager import get_session_messages
from .utils.logging import setup_logging

logger = setup_logging()

router = APIRouter()

@router.get("/sessions", response_model=List[ConversationSessionResponse])
def get_sessions(
    chat_id: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Get conversation sessions with optional filters.
    """
    query = db.query(ConversationSession)

    if chat_id:
        query = query.filter(ConversationSession.chat_id == chat_id)

    if date_from:
        query = query.filter(ConversationSession.session_start >= date_from)

    if date_to:
        query = query.filter(ConversationSession.session_end <= date_to)

    sessions = query.order_by(desc(ConversationSession.session_start)).all()
    return sessions

@router.get("/sessions/{session_id}", response_model=SessionWithMessagesResponse)
def get_session_with_messages(session_id: UUID, db: Session = Depends(get_db)):
    """
    Get a specific session with its messages and AI extract.
    """
    session = db.query(ConversationSession).filter(ConversationSession.session_id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = get_session_messages(db, session_id)
    extract = db.query(AISessionExtract).filter(AISessionExtract.session_id == session_id).first()

    return {
        "session": session,
        "messages": messages,
        "extract": extract
    }

@router.get("/sessions/{session_id}/extract", response_model=Optional[AISessionExtractResponse])
def get_session_extract(session_id: UUID, db: Session = Depends(get_db)):
    """
    Get the AI extract for a specific session.
    """
    extract = db.query(AISessionExtract).filter(AISessionExtract.session_id == session_id).first()
    if not extract:
        raise HTTPException(status_code=404, detail="Extract not found")
    return extract

@router.get("/chats/{chat_id}/messages", response_model=List[WhatsAppMessageRawResponse])
def get_chat_messages(
    chat_id: str,
    limit: int = Query(50, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """
    Get messages for a specific chat, ordered by timestamp descending.
    """
    messages = db.query(WhatsAppMessageRaw).filter(
        WhatsAppMessageRaw.chat_id == chat_id
    ).order_by(desc(WhatsAppMessageRaw.received_at)).limit(limit).all()

    return messages