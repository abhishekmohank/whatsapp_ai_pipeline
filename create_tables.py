#!/usr/bin/env python3
"""
Database setup script for WhatsApp Conversation Ingestion + AI Extraction API.
Run this script to create all database tables.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Use environment variable if set, otherwise default to localhost
if not os.getenv("DATABASE_URL"):
    os.environ["DATABASE_URL"] = "postgresql://postgres:mypassword@localhost/whatsapp_db"

from app.database import Base, engine
# Import all models to ensure they are registered with Base
from app import models

def create_tables():
    """Create all database tables."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

if __name__ == "__main__":
    create_tables()