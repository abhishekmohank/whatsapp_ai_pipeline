from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class WhatsAppWebhookPayload(BaseModel):
    message_id: str
    timestamp: datetime
    from_phone: str
    chat_id: str
    chat_type: str  # 'group' or 'direct'
    sender_name: Optional[str]
    message_type: str  # 'text', 'image', etc.
    text: Optional[str]
    media_url: Optional[str]
    raw_payload: Dict[str, Any]


# --- extraction validation models ---

class ExtractionEntities(BaseModel):
    people: List[str]
    phone_numbers: List[str]
    dates: List[str]
    locations: List[str]
    intent: str

class AIExtractionSchema(BaseModel):
    summary: str
    key_points: List[str]
    action_items: List[str]
    entities: ExtractionEntities

class ConversationSessionResponse(BaseModel):
    session_id: uuid.UUID
    chat_id: str
    chat_type: str
    session_start: datetime
    session_end: datetime
    message_count: int

class WhatsAppMessageRawResponse(BaseModel):
    id: uuid.UUID
    provider_message_id: str
    received_at: datetime
    from_phone: str
    chat_id: str
    chat_type: str
    sender_name: Optional[str]
    message_type: str
    text: Optional[str]
    media_url: Optional[str]
    raw_payload: Dict[str, Any]

class AISessionExtractResponse(BaseModel):
    session_id: uuid.UUID
    summary: Optional[str]
    key_points: List[str]
    action_items: List[str]
    entities: Dict[str, Any]
    model_name: Optional[str]
    latency_ms: Optional[int]
    token_usage: Optional[int]

class SessionWithMessagesResponse(BaseModel):
    session: ConversationSessionResponse
    messages: List[WhatsAppMessageRawResponse]
    extract: Optional[AISessionExtractResponse]

class FailedJobResponse(BaseModel):
    id: uuid.UUID
    job_type: str
    session_id: Optional[uuid.UUID]
    error_message: str
    error_payload: Dict[str, Any]
    created_at: datetime