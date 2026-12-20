from sqlalchemy import create_engine  # create_engine builds the connection to the database
from sqlalchemy.orm import DeclarativeBase, sessionmaker  # DeclarativeBase is the parent for table classes, sessionmaker creates sessions
from app.config import settings  # settings holds the values read from the .env file (app/config.py)

# The engine manages the connections to PostgreSQL using DATABASE_URL
engine = create_engine(settings.DATABASE_URL)

# A factory: each call to SessionLocal() gives a new session.
# A session is what we use to read, add, update and commit data.
SessionLocal = sessionmaker(bind=engine)

# All models (User, Document, AuditLog) inherit from this class,
# so SQLAlchemy knows which tables to create
class Base(DeclarativeBase):
    pass


def get_db():
    """Gives each request its own database session and closes it after."""
    # "with" closes the session automatically, even if an error occurs
    with SessionLocal() as db:
        # Generator : yield handles the session to the API function (via Depends(get_db)) and resumes here to close it once the request is finished
        yield db  