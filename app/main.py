from fastapi import FastAPI
from .webhook import router as webhook_router
from .api_routes import router as api_router
from .utils.logging import setup_logging

# Setup logging
logger = setup_logging()

app = FastAPI(
    title="WhatsApp Conversation Ingestion + AI Extraction API",
    description="A production-ready service for processing WhatsApp messages, sessionizing conversations, and extracting AI insights.",
    version="1.0.0"
)

# Include routers
app.include_router(webhook_router)
app.include_router(api_router, prefix="/api", tags=["API"])

@app.get("/")
def root():
    return {"message": "WhatsApp Conversation Ingestion + AI Extraction API"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}