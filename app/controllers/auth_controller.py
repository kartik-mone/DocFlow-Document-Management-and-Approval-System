from fastapi import APIRouter, Depends  # APIRouter groups related APIs, Depends injects things a function needs
from sqlalchemy.orm import Session  # Session is the type of the database session
from app.database import get_db  # get_db opens a session for each request and closes it afterwards
from app.schemas.auth import Login, Signup  # Schemas that validate the request body
from app.services import auth_service  # The business logic for signup and login


# All URLs here start with /auth. "tags" groups them on the /docs page
router = APIRouter(prefix="/auth", tags=["Auth"])

# POST /auth/signup, returns 201 (Created) on success
@router.post("/signup", status_code=201)
def signup(data: Signup, db: Session = Depends(get_db)):
    # FastAPI has already validated "data" (email format, matching passwords).
    # The service saves the user and generates the Employee ID
    return auth_service.signup(db, data)


# POST /auth/login
@router.post("/login")
def login(data: Login, db: Session = Depends(get_db)):
    # The service checks Email/Employee ID and password,
    # then returns a JWT access token
    return auth_service.login(db, data)