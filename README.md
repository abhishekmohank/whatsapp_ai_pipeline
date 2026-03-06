# WhatsApp Conversation Ingestion + AI Extraction API

A production-ready FastAPI service for processing WhatsApp messages, grouping them into conversation sessions, and extracting AI-powered insights using OpenAI.

## Architecture Overview

The application is structured as a traditional web API with the following components:

1. **FastAPI app (`app/main.py`)** – Initializes routers and logging.
2. **Routers (`app/webhook.py`, `app/api_routes.py`)** – Handle incoming webhook requests and expose REST endpoints.
3. **Database layer (`app/database.py`, `app/models.py`)** – SQLAlchemy models and session management for PostgreSQL.
4. **Session manager (`app/session_manager.py`)** – Logic for grouping messages into conversation sessions based on chat ID and inactivity or daily boundaries.
5. **AI extraction (`app/ai_extractor.py`)** – Background task that calls OpenAI, validates output, and writes results to the database.
6. **Utilities (`app/utils/`)** – Structured logging, retry decorator, and other helpers.

Services are orchestrated via Docker Compose for local development or production deployment.

## Database Schema

The following tables back the core functionality:

- **`whatsapp_messages_raw`** – Stores incoming webhook payloads with `provider_message_id` unique to ensure idempotency.
- **`conversation_sessions`** – Tracks sessions grouped by `chat_id` with start/end timestamps and message counts.
- **`session_messages`** – Many‑to‑many link table associating raw messages with sessions.
- **`ai_session_extracts`** – Holds structured AI insights per session. Upsert logic ensures a single row per session.
- **`failed_jobs`** – Records errors from background operations (AI parsing/validation, database problems) for observability.

These tables are defined in `app/models.py` and created with `create_tables.py`.

## Features

- **Webhook Ingestion**: Receive WhatsApp messages via webhook with idempotent storage
- **Session Management**: Automatically group messages into conversations based on chat ID and timing rules
- **AI Extraction**: Use OpenAI GPT to extract summaries, key points, action items, and entities from conversations. Outputs are validated against a strict JSON schema before saving.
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
- Docker & Docker Compose for containerization

## Quick Start (Docker - Recommended)

### Prerequisites
- Docker
- Docker Compose

### Setup

1. **Clone and configure:**
   ```bash
   git clone <repo>
   cd whatsapp_ai_pipeline
   ```

2. **Create `.env` file:**
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   WEBHOOK_SECRET=your_webhook_secret_here
   ```

3. **Start services:**
   ```bash
   docker-compose up --build
   ```

4. **Access the API:**
   - API: http://localhost:8000
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

5. **Stop services:**
   ```bash
   docker-compose down
   ```

## Local Development Setup (Non-Docker)

### Prerequisites
- Python 3.13+
- PostgreSQL 15+

### Setup

1. **Clone and install dependencies:**
   ```bash
   git clone <repo>
   cd whatsapp_ai_pipeline
   pip install -r requirements.txt
   ```

2. **Set up PostgreSQL database:**
   ```sql
   CREATE DATABASE whatsapp_db;
   ```

3. **Configure environment variables in `.env`:**
   ```env
   DATABASE_URL=postgresql://postgres:mypassword@localhost/whatsapp_db
   OPENAI_API_KEY=your_openai_api_key_here
   WEBHOOK_SECRET=your_webhook_secret_here
   LOG_LEVEL=INFO                  # optional, defaults to INFO
   SESSION_TIMEOUT_MINUTES=30      # inactivity window for sessions
   AI_MAX_RETRIES=3                # number of retries for OpenAI calls
   AI_BACKOFF_FACTOR=2.0           # exponential backoff multiplier
   ```

4. **Create database tables:**
   ```bash
   python create_tables.py
   ```

5. **Start the server:**
   ```bash
   uvicorn app.main:app --reload
   ```

## API Endpoints

### Health Check
- `GET /health` - Server health status
- `GET /` - Root endpoint

### Webhook
- `POST /webhook/whatsapp` - Receive WhatsApp messages (requires `x-webhook-secret` header)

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

## Docker Deployment

### Docker Compose Services

**PostgreSQL Database:**
- Image: postgres:15-alpine
- Container: `whatsapp_db`
- Port: 5432
- Volume: `postgres_data` (persistent storage)
- Credentials: postgres/mypassword

**FastAPI Application:**
- Container: `whatsapp_api`
- Port: 8000
- Hot-reload enabled for development
- Automatic database table creation on startup

### Docker Commands

```bash
# Start all services (builds image if needed)
docker-compose up --build

# Run in background
docker-compose up -d --build

# View logs
docker-compose logs -f api
docker-compose logs -f db

# Stop services
docker-compose down

# Remove volumes (clean slate)
docker-compose down -v

# Run a single command in app container
docker-compose exec api python create_tables.py
```

### Environment Variables in Docker

The `docker-compose.yml` file uses a `.env` file for sensitive data:
```env
OPENAI_API_KEY=your_openai_api_key_here
WEBHOOK_SECRET=your_webhook_secret_here
```

The following are automatically configured in docker-compose.yml:
- `DATABASE_URL=postgresql://postgres:mypassword@db:5432/whatsapp_db`
- `LOG_LEVEL=INFO`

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

- **Webhook Validation**: Requests validated with `x-webhook-secret` header
- **Environment Variables**: Sensitive data stored in `.env` (not committed to git)
- **Idempotency**: Message insertion prevents duplicates
- **Container Security**: Run Docker containers with minimal privileges
- **Network**: Database only accessible to API container in Docker network
- **Password Management**: Default Docker credentials should be changed in production

## Troubleshooting

### Docker Issues

**Port already in use:**
```bash
# Find and kill the process using port 8000
lsof -i :8000
kill -9 <PID>

# Or use a different port in docker-compose.yml
```

**Database connection failed:**
- Ensure PostgreSQL container is healthy: `docker-compose ps`
- Check logs: `docker-compose logs db`
- Wait for database to fully initialize (health check passes)

**Hot-reload not working:**
- Ensure volumes are properly mounted in docker-compose.yml
- Restart the container: `docker-compose restart api`

### Local Development Issues

**SQLAlchemy compatibility:**
- Requires SQLAlchemy 2.0.48+ for Python 3.13
- Upgrade: `pip install --upgrade sqlalchemy`

**PostgreSQL connection:**
- Verify PostgreSQL is running
- Check credentials in `.env`
- Ensure database `whatsapp_db` exists

**Module not found errors:**
- Install dependencies: `pip install -r requirements.txt`
- Ensure virtual environment is activated