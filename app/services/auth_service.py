from fastapi import HTTPException # HTTPException returns an error response to the client
from sqlalchemy import func, or_, select  # Helpers to build queries: database functions, OR condition, SELECT
from app.core.security import create_token, hash_password, verify_password  # Password hashing and JWT functions
from app.models import AuditLog, User  # Table models



def signup(db, data):
    email = data.email.lower()      # Store emails in lowercase, so A@x.com and a@x.com count as the same
    
    # Stop if this email is already registered (409 = Conflict)
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    
    password_hash = hash_password(data.password)      # Never save the real password, only its hash
    
    # New user object. The role defaults to "employee"
    user = User(first_name=data.first_name, last_name=data.last_name, email=email, password_hash=password_hash)
    
    db.add(user)
    db.flush()      # flush sends the INSERT without committing, which gives us user.id
    
    # Generate the Employee ID: EMP0001, EMP0002...
    user.employee_id = f"EMP{user.id:04d}"
    
    db.add(AuditLog(user_id=user.id, action="SIGNUP", detail=email)) # Record the signup, then save everything together
    db.commit()
    
    return {"message": "Signup successful", "employee_id": user.employee_id}




def login(db, data):
    # identifier can be an email or an Employee ID; remove extra spaces
    value = data.identifier.strip()

    # Find a user whose email OR Employee ID matches
    user = db.scalar(select(User).where(or_(User.email == value.lower(), User.employee_id == func.upper(value))))
    
    # Same message for every failure, so attackers can't tell which part was wrong
    if not user or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    
    # Record the login
    db.add(AuditLog(user_id=user.id, action="LOGIN", detail=user.email))
    db.commit()
    
    # The client sends this token with later requests
    return {"access_token": create_token(user.id), "token_type": "bearer"}