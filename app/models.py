from sqlalchemy import Column, String, DateTime, Text, JSON, Integer, ForeignKey, UUID, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from .database import Base

class WhatsAppMessageRaw(Base):
    __tablename__ = "whatsapp_messages_raw"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_message_id = Column(String, unique=True, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow)
    from_phone = Column(String, nullable=False)
    chat_id = Column(String, nullable=False)
    chat_type = Column(String, nullable=False)  # 'group' or 'direct'
    sender_name = Column(String)
    message_type = Column(String, nullable=False)  # 'text', 'image', etc.
    text = Column(Text)
    media_url = Column(String)
    raw_payload = Column(JSONB)

class ConversationSession(Base):
    __tablename__ = "conversation_sessions"

    session_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_id = Column(String, nullable=False)
    chat_type = Column(String, nullable=False)
    session_start = Column(DateTime, nullable=False)
    session_end = Column(DateTime, nullable=False)
    message_count = Column(Integer, default=0)

class SessionMessage(Base):
    __tablename__ = "session_messages"

    session_id = Column(UUID(as_uuid=True), ForeignKey("conversation_sessions.session_id"), primary_key=True)
    raw_message_id = Column(UUID(as_uuid=True), ForeignKey("whatsapp_messages_raw.id"), primary_key=True)

class AISessionExtract(Base):
    __tablename__ = "ai_session_extracts"

    session_id = Column(UUID(as_uuid=True), ForeignKey("conversation_sessions.session_id"), primary_key=True)
    summary = Column(Text)
    key_points = Column(JSON)  # JSON array
    action_items = Column(JSON)  # JSON array
    entities = Column(JSON)  # JSON object
    model_name = Column(String)
    latency_ms = Column(Integer)
    token_usage = Column(Integer)

class FailedJob(Base):
    __tablename__ = "failed_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_type = Column(String, nullable=False)
    session_id = Column(UUID(as_uuid=True))
    error_message = Column(Text)
    error_payload = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)