import openai
import json
import time
from typing import Dict, Any, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
import os
from .models import AISessionExtract, FailedJob
from .session_manager import get_session_messages
from .utils.retry import retry_sync
from .utils.logging import setup_logging
from .schemas import AIExtractionSchema

# configure retry parameters from environment
MAX_RETRIES = int(os.getenv("AI_MAX_RETRIES", "3"))
BACKOFF_FACTOR = float(os.getenv("AI_BACKOFF_FACTOR", "2.0"))

logger = setup_logging()

client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

EXTRACTION_PROMPT = """
Analyze the following WhatsApp conversation and extract structured insights.

Conversation:
{messages}

Please provide a JSON response with the following structure:
{
  "summary": "Brief summary of the conversation",
  "key_points": ["Point 1", "Point 2", ...],
  "action_items": ["Action 1", "Action 2", ...],
  "entities": {
    "people": ["Person 1", "Person 2", ...],
    "phone_numbers": ["+1234567890", ...],
    "dates": ["2023-12-01", ...],
    "locations": ["Location 1", ...],
    "intent": "support",  # one of support, sales, complaint, enquiry, general
  }
}

Ensure the output is valid JSON.
"""

@retry_sync(max_retries=MAX_RETRIES, backoff_factor=BACKOFF_FACTOR, exceptions=(openai.OpenAIError, Exception))
def extract_insights(session_id: UUID, db: Session) -> Optional[Dict[str, Any]]:
    """
    Extract insights from a conversation session using OpenAI.
    """
    try:
        # Get messages for the session
        messages = get_session_messages(db, session_id)
        if not messages:
            logger.warning(f"No messages found for session {session_id}")
            return None

        # Format messages for the prompt
        message_texts = []
        for msg in messages:
            sender = msg.sender_name or msg.from_phone
            message_texts.append(f"{sender}: {msg.text or '[Media message]'}")

        conversation_text = "\n".join(message_texts)

        prompt = EXTRACTION_PROMPT.format(messages=conversation_text)

        start_time = time.time()

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.3
        )

        latency_ms = int((time.time() - start_time) * 1000)
        token_usage = response.usage.total_tokens

        content = response.choices[0].message.content.strip()

        # Parse JSON response
        try:
            insights = json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response as JSON: {content}")
            # log failure and store in failed_jobs
            raise e

        # Validate with pydantic schema
        try:
            AIExtractionSchema.parse_obj(insights)
        except Exception as ve:
            logger.error(f"Validation failed for extraction output: {ve}")
            # persist failed job with payload
            failed_job = FailedJob(
                job_type="ai_extraction_validation",
                session_id=session_id,
                error_message=str(ve),
                error_payload={"response": content}
            )
            db.add(failed_job)
            db.commit()
            raise ve

        return {
            "insights": insights,
            "model_name": response.model,
            "latency_ms": latency_ms,
            "token_usage": token_usage
        }

    except Exception as e:
        logger.error(f"AI extraction failed for session {session_id}: {e}")
        # Insert failed job
        failed_job = FailedJob(
            job_type="ai_extraction",
            session_id=session_id,
            error_message=str(e),
            error_payload={"session_id": session_id}
        )
        db.add(failed_job)
        db.commit()
        raise e

def save_extraction(db: Session, session_id: UUID, extraction_data: Dict[str, Any]):
    """
    Save the AI extraction results to the database using UPSERT.
    If a row for the session already exists we update its contents.
    """
    # build values dict
    vals = {
        "session_id": session_id,
        "summary": extraction_data["insights"]["summary"],
        "key_points": extraction_data["insights"]["key_points"],
        "action_items": extraction_data["insights"]["action_items"],
        "entities": extraction_data["insights"]["entities"],
        "model_name": extraction_data["model_name"],
        "latency_ms": extraction_data["latency_ms"],
        "token_usage": extraction_data["token_usage"]
    }

    stmt = insert(AISessionExtract).values(**vals)
    stmt = stmt.on_conflict_do_update(
        index_elements=[AISessionExtract.session_id],
        set_=vals
    )
    db.execute(stmt)
    db.commit()