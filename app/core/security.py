
from datetime import datetime, timedelta, timezone  # Used to set when the token expires
import jwt  # PyJWT: creates and reads JWT tokens
from argon2 import PasswordHasher  # Argon2: a secure password hashing algorithm
from argon2.exceptions import VerifyMismatchError  # Raised when the password doesn't match the hash
from app.config import settings  # Gives us SECRET_KEY from .env

# One hasher object, reused for all passwords
hasher = PasswordHasher()

def hash_password(password: str) -> str:
    # Used at signup. We store only this hash, never the real password
    return hasher.hash(password)



def verify_password(password: str, hashed: str) -> bool:
    # Used at login: checks the typed password against the stored hash
    try:
        # Note the order: stored hash first, then the password
        return hasher.verify(hashed, password)
    except VerifyMismatchError:
        return False



def create_token(user_id: int) -> str:
    
    expires = datetime.now(timezone.utc) + timedelta(minutes=60)  # Token is valid for 60 minutes, after that the user must log in again
    
    # "sub" (subject) says whose token it is, "exp" is the expiry time.
    # SECRET_KEY signs the token so nobody can change it unnoticed.
    # The contents are not encrypted, so never put passwords in a token
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.SECRET_KEY, algorithm="HS256")