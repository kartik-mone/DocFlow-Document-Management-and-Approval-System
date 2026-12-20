# Purpose: turn an existing account into the first admin.
# Only an admin can change roles through the API, so the first one is set here.
# Usage: python create_admin.py you@company.com
# Sign up first, then run this once to make that account the admin.

# sys reads what you type after the file name in the terminal
import sys
from sqlalchemy import select  # Builds SELECT queries
from app.database import SessionLocal # Creates a database session (app/database.py)
from app.models import User  # The users table

# Open a session; "with" closes it automatically
with SessionLocal() as db:
    # sys.argv[1] is the email typed in the command
    user = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
    
    # Stop with a message if no account has this email
    if not user:
        sys.exit("User not found. Sign up first.")
        
    # Change the role and save it
    user.role = "admin"
    db.commit()
    print("Done:", user.email, "is now admin")