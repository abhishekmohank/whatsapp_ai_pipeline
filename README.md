# WhatsApp Conversation Ingestion + AI Extraction API

A production-ready FastAPI service for processing WhatsApp messages, grouping them into conversation sessions, and extracting AI-powered insights using OpenAI.

## Features

- **Webhook Ingestion**: Receive WhatsApp messages via webhook with idempotent storage
- **Session Management**: Automatically group messages into conversations based on chat ID and timing rules
- **AI Extraction**: Use OpenAI GPT to extract summaries, key points, action items, and entities from conversations
- **REST API**: Query sessions, messages, and AI extracts
- **Reliability**: Retry logic, error handling, structured logging
- **Security**: Webhook secret validation

## Tech Stack

- Python 3.11+
- FastAPI
- SQLAlchemy ORM
- PostgreSQL
- OpenAI API
- Pydantic for validation
- Uvicorn server

## Setup

1. **Clone and install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up PostgreSQL database:**
   ```sql
   CREATE DATABASE whatsapp_db;
   ```

3. **Configure environment variables in `.env`:**
   ```env
   DATABASE_URL=postgresql://user:password@localhost/whatsapp_db
   OPENAI_API_KEY=your_openai_api_key_here
   WEBHOOK_SECRET=your_webhook_secret_here
   LOG_LEVEL=INFO
   ```

4. **Run database migrations (create tables):**
   ```bash
   python -c "from app.database import Base, engine; Base.metadata.create_all(bind=engine)"
   ```

5. **Start the server:**
   ```bash
   uvicorn app.main:app --reload
   ```

## API Endpoints

### Webhook
- `POST /webhook/whatsapp` - Receive WhatsApp messages

### REST API
- `GET /api/sessions` - List conversation sessions (with optional filters)
- `GET /api/sessions/{session_id}` - Get session with messages and extract
- `GET /api/sessions/{session_id}/extract` - Get AI extract for session
- `GET /api/chats/{chat_id}/messages` - Get messages for a chat

## Example Webhook Payload

```json
{
  "message_id": "msg_123456",
  "timestamp": "2023-12-01T10:00:00Z",
  "from_phone": "+1234567890",
  "chat_id": "chat_789",
  "chat_type": "direct",
  "sender_name": "John Doe",
  "message_type": "text",
  "text": "Hello, I need help with my order",
  "media_url": null,
  "raw_payload": {
    "id": "msg_123456",
    "from": "+1234567890",
    "type": "text",
    "text": {"body": "Hello, I need help with my order"}
  }
}
```

## Test the Webhook

```bash
curl -X POST "http://localhost:8000/webhook/whatsapp" \
  -H "Content-Type: application/json" \
  -H "x-webhook-secret: your_webhook_secret_here" \
  -d '{
    "message_id": "test_msg_001",
    "timestamp": "2023-12-01T10:00:00Z",
    "from_phone": "+1234567890",
    "chat_id": "test_chat_001",
    "chat_type": "direct",
    "sender_name": "Test User",
    "message_type": "text",
    "text": "This is a test message for AI extraction",
    "media_url": null,
    "raw_payload": {"test": true}
  }'
```

## Sessionization Rules

- Messages are grouped by `chat_id`
- New session starts when:
  - First message in a chat
  - Message is from a different day than the last message
  - Inactivity gap > 30 minutes

## AI Extraction

Extracts the following from conversations:
- **Summary**: Brief overview
- **Key Points**: Main discussion points
- **Action Items**: Tasks or follow-ups
- **Entities**: People, phone numbers, dates, locations, intent tags

Uses GPT-3.5-turbo with retry logic and exponential backoff.

## Database Schema

- `whatsapp_messages_raw`: Raw message storage
- `conversation_sessions`: Session metadata
- `session_messages`: Message-session relationships
- `ai_session_extracts`: AI extraction results
- `failed_jobs`: Failed extraction attempts

## Monitoring

- Structured JSON logging
- Health check endpoint: `GET /health`
- Failed jobs table for tracking errors

## Security

- Webhook requests validated with `x-webhook-secret` header
- Environment variables for sensitive data
- Idempotent message insertion prevents duplicates