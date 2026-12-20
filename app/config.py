# BaseSettings loads values automatically from environment variables and .env
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Values are read from the .env file."""
    # Tells Pydantic which file to read
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # No default value, so these are required: the app won't start without them
    DATABASE_URL: str          # PostgreSQL connection string (database.py)
    SECRET_KEY: str            # signs and verifies JWT tokens (security.py, permissions.py)

    # These have defaults, so they are optional (used in utils/email.py)
    SMTP_HOST: str = ""        # mail server; if empty, emails print in the terminal
    SMTP_PORT: int = 587       # standard port for email with STARTTLS
    SMTP_USER: str = ""        # sender's email address
    SMTP_PASSWORD: str = ""    # app password, not your normal Gmail password

# Created once here; other files use: from app.config import settings
settings = Settings()