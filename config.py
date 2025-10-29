import os
from dotenv import load_dotenv

load_dotenv()

# Database configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_USER = os.getenv("POSTGRES_USER", "genai")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "genai123")
POSTGRES_DB = os.getenv("POSTGRES_DB", "genai_db")

DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

# Google Cloud / Vertex AI
PROJECT_ID = os.getenv("PROJECT_ID", "your-project-id")
GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "/path/to/credentials.json")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "your-api-key-here")


# Upload directories
UPLOAD_DIR = "uploads"
GENERATED_DATA_DIR = "generated_data"

# Langfuse (optional - can be omitted)
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", None)
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", None)
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

