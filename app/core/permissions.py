import jwt  # PyJWT: used here to read and verify the token
from fastapi import Depends, HTTPException  # Depends injects values, HTTPException returns an error response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer  # HTTPBearer reads the "Authorization: Bearer <token>" header
from sqlalchemy.orm import Session
from app.config import settings  # SECRET_KEY, database session and the User table
from app.database import get_db
from app.models import User


bearer = HTTPBearer() # Rejects the request if the Bearer token is missing

# Authentication: "Who are you?"
def current_user(token: HTTPAuthorizationCredentials = Depends(bearer),  db: Session = Depends(get_db)) -> User:
    """Reads the JWT and returns the logged-in user."""
    
    try:
        # Checks the signature and expiry, then returns the token's data.
        # token.credentials is the token string itself
        data = jwt.decode(token.credentials, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")
    
    
    user = db.get(User, int(data["sub"]))  # "sub" holds the user ID as text, so convert it to int
    
    # Blocks deleted or deactivated users, even if their token is still valid
    if not user or not user.is_active:
        raise HTTPException(401, "User not available")
    return user




# Authorization: "What are you allowed to do?"
# Example: Depends(require("manager", "admin"))
def require(*roles):
    """Allows only the given roles."""
    
    # current_user runs first, so the user is already logged in here
    def check(user: User = Depends(current_user)):
        
        if user.role not in roles:
            raise HTTPException(403, "You do not have permission")
        return user
    
    return check  # Return the function itself so FastAPI can call it on each request