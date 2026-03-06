from fastapi import APIRouter, HTTPException, Header, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import Optional
from uuid import UUID
import os
from .database import get_db
from .models import WhatsAppMessageRaw
from .schemas import WhatsAppWebhookPayload
from .session_manager import get_or_create_session, add_message_to_session
from .ai_extractor import extract_insights, save_extraction
from .utils.logging import setup_logging

logger = setup_logging()

router = APIRouter()

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

@router.post("/webhook/whatsapp")
async def whatsapp_webhook(
    payload: WhatsAppWebhookPayload,
    background_tasks: BackgroundTasks,
    x_webhook_secret: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Webhook endpoint for WhatsApp messages.
    Validates the webhook secret and stores the message.
    Triggers sessionization and AI extraction in the background.
    """
    # Validate webhook secret
    expected_secret = os.getenv("WEBHOOK_SECRET")
    if x_webhook_secret != expected_secret:
        logger.warning(f"Invalid webhook secret. Expected: {expected_secret}, Got: {x_webhook_secret}")
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    try:
        # Check if message already exists (idempotent)
        existing = db.query(WhatsAppMessageRaw).filter(
            WhatsAppMessageRaw.provider_message_id == payload.message_id
        ).first()
        if existing:
            logger.info(f"Message {payload.message_id} already exists, skipping")
            return {"status": "duplicate", "message_id": payload.message_id}

        # Create message record
        message = WhatsAppMessageRaw(
            provider_message_id=payload.message_id,
            received_at=payload.timestamp,
            from_phone=payload.from_phone,
            chat_id=payload.chat_id,
            chat_type=payload.chat_type,
            sender_name=payload.sender_name,
            message_type=payload.message_type,
            text=payload.text,
            media_url=payload.media_url,
            raw_payload=payload.raw_payload
        )
        db.add(message)
        db.commit()
        db.refresh(message)

        logger.info(f"Stored message {payload.message_id}")

        # Sessionize the message
        session = get_or_create_session(db, payload.chat_id, payload.chat_type, payload.timestamp)
        add_message_to_session(db, session, message)
        db.commit()

        logger.info(f"Added message to session {session.session_id}")

        # Trigger AI extraction in background
        background_tasks.add_task(process_ai_extraction, session.session_id)

        return {"status": "success", "message_id": payload.message_id, "session_id": session.session_id}

    except IntegrityError:
        db.rollback()
        logger.warning(f"Duplicate message {payload.message_id}")
        return {"status": "duplicate", "message_id": payload.message_id}
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

def process_ai_extraction(session_id: UUID):
    """
    Background task to process AI extraction for a session.
    """
    # Create a new db session for the background task
    from .database import SessionLocal
    db = SessionLocal()
    try:
        logger.info(f"Starting AI extraction for session {session_id}")
        extraction_data = extract_insights(session_id, db)
        if extraction_data:
            save_extraction(db, session_id, extraction_data)
            logger.info(f"AI extraction completed for session {session_id}")
        else:
            logger.warning(f"No extraction data for session {session_id}")
    except Exception as e:
        logger.error(f"AI extraction failed for session {session_id}: {e}")
        # Failed job is already inserted in extract_insights
    finally:
        db.close()