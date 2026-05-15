import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY       = os.getenv("SECRET_KEY", "change-me")
    FLASK_ENV        = os.getenv("FLASK_ENV", "production")
    DEBUG            = os.getenv("FLASK_DEBUG", "0") == "1"

    DB_HOST          = os.getenv("DB_HOST", "localhost")
    DB_PORT          = int(os.getenv("DB_PORT", 3306))
    DB_USER          = os.getenv("DB_USER", "root")
    DB_PASSWORD      = os.getenv("DB_PASSWORD", "")
    DB_NAME          = os.getenv("DB_NAME", "pharma_db")
    POOL_SIZE        = int(os.getenv("POOL_SIZE", 5))

    JWT_SECRET       = os.getenv("JWT_SECRET", SECRET_KEY)
    JWT_ALGORITHM    = "HS256"
    JWT_EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", 8))

    # Pagination — zero-based, default size=10
    DEFAULT_PAGE_SIZE = int(os.getenv("DEFAULT_PAGE_SIZE", 10))
    MAX_PAGE_SIZE     = int(os.getenv("MAX_PAGE_SIZE", 100))