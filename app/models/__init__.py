from datetime import datetime  # Type for the date and time column
from sqlalchemy import ForeignKey, func  # ForeignKey links tables, func calls database functions such as now() 
from sqlalchemy.orm import Mapped, mapped_column  # Mapped and mapped_column define table columns
from app.database import Base  # Parent class for all tables (app/database.py)

# Each class is one table, each attribute is one column.
# Mapped[str] means required; Mapped[str | None] means it can be empty

# Everyone who signs up
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)            # auto-generated ID
    # Can be empty only for a moment: it is set right after the ID is created
    employee_id: Mapped[str | None] = mapped_column(unique=True) # EMP0001
    first_name: Mapped[str]
    last_name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)              # no duplicates
    password_hash: Mapped[str]                                   # never the real password
    role: Mapped[str] = mapped_column(default="employee")        # employee, manager, admin
    is_active: Mapped[bool] = mapped_column(default=True)        # False = deactivated
    
    
    

# Uploaded documents and their approval status
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    # Who uploaded it; index makes searching by owner faster
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str]
    filename: Mapped[str]    # original name
    file_path: Mapped[str]   # where it is saved
    status: Mapped[str] = mapped_column(default="DRAFT", index=True)  # DRAFT, PENDING, APPROVED, REJECTED
    reject_reason: Mapped[str | None]                                # filled only when rejected
    version: Mapped[int] = mapped_column(default=1)                  # +1 on each re-upload




# History of who did what
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))     # who did it
    action: Mapped[str]                                              # SIGNUP, LOGIN, UPLOAD...
    detail: Mapped[str]                                              # extra information
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())  # set by the database