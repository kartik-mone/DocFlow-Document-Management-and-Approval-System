# APIRouter groups APIs, Depends injects values, HTTPException returns errors
from fastapi import APIRouter, Depends, HTTPException

# func gives database functions like COUNT, select builds queries
from sqlalchemy import func, select
from sqlalchemy.orm import Session

# Role check, database session, table models and the update schema
from app.core.permissions import require
from app.database import get_db
from app.models import AuditLog, Document, User
from app.schemas.auth import UserUpdate

# Every API in this file is admin only
router = APIRouter(prefix="/admin", tags=["Admin"])
admin_only = require("admin")  # Allows only users with the "admin" role (others get 403)


# PATCH /admin/users/EMP0002: change a user's role or activate/deactivate them
@router.patch("/users/{employee_id}")
def update_user(employee_id: str, data: UserUpdate, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    
    user = db.scalar(select(User).where(User.employee_id == employee_id))  # Find the user by Employee ID
    if not user:
        raise HTTPException(404, "User not found")
    
    user.role, user.is_active = data.role, data.is_active # Apply the new values (is_active is True if not sent)
    
    # Record which admin made the change
    db.add(AuditLog(user_id=admin.id, action="USER_UPDATE", detail=f"{employee_id} {data.role} active={data.is_active}"))
    db.commit()
    return {"message": "User updated"}




# GET /admin/dashboard: summary counts
# "dependencies=" runs the admin check when we don't need the user object
@router.get("/dashboard", dependencies=[Depends(admin_only)])
def dashboard(db: Session = Depends(get_db)):
    # Small helper: counts rows in a table, with optional conditions
    def count(model, *filters):
        return db.scalar(select(func.count()).select_from(model).where(*filters))
    
    return {"total_users": count(User),
            "total_documents": count(Document),
            "pending": count(Document, Document.status == "PENDING"),
            "approved": count(Document, Document.status == "APPROVED"),
            "rejected": count(Document, Document.status == "REJECTED")
            }




# GET /admin/activity or /admin/activity?user_id=3
@router.get("/activity", dependencies=[Depends(admin_only)])
def activity(user_id: int | None = None, db: Session = Depends(get_db)):
    
    query = select(AuditLog).order_by(AuditLog.id.desc()).limit(100)  # Latest 100 log entries, newest first
    
    # Filter by user only if user_id was given
    if user_id:
        query = query.where(AuditLog.user_id == user_id)
        
    # Convert the database objects into JSON-friendly dictionaries
    return [{"user_id": a.user_id, "action": a.action, "detail": a.detail, "time": a.created_at} for a in db.scalars(query)]