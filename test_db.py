#!/usr/bin/env python3
"""
Test database connection.
"""

import os
from dotenv import load_dotenv
load_dotenv()

print(f"DATABASE_URL: {os.getenv('DATABASE_URL')}")

from app.database import engine
from sqlalchemy import text

try:
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        print("Database connection successful!")
        print(f"Test query result: {result.fetchone()}")
except Exception as e:
    print(f"Database connection failed: {e}")