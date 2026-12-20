from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile  # BackgroundTasks runs work after the response; File, Form, UploadFile handle uploads
from fastapi.responses import FileResponse # Sends a saved file back to the client
from sqlalchemy import select
from sqlalchemy.orm import Session

# Login check and role check
from app.core.permissions import current_user, require
from app.database import get_db
from app.models import Document, User


from app.schemas.auth import Reject  # Reject holds the manager's rejection message


from app.services import document_service as service  # Business logic for documents

# All URLs here start with /documents
router = APIRouter(prefix="/documents", tags=["Documents"])


# POST /documents: upload a new file (status DRAFT)
# Sent as form-data, so we use Form and File instead of JSON
@router.post("", status_code=201)
def upload(title: str = Form(...), file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.upload(db, user, title, file)




# GET /documents: the logged-in user's own documents
@router.get("")
def my_documents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).where(Document.owner_id == user.id))  # Shows status and the rejection message
    return [service.view(d) for d in docs]  # view() hides the server's file path



# GET /documents/pending: waiting for approval (manager and admin only)
@router.get("/pending")
def pending(user: User = Depends(require("manager", "admin")), db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).where(Document.status == "PENDING"))
    return [service.view(d) for d in docs]




# GET /documents/1/download
@router.get("/{doc_id}/download")
def download(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = service.get_doc(db, doc_id, user)  # get_doc also checks that this user is allowed to see the document
    return FileResponse(doc.file_path, filename=doc.filename)  # filename= gives the download its original name




# PUT /documents/1/reupload: owner replaces a REJECTED file, back to DRAFT
@router.put("/{doc_id}/reupload")
def reupload(doc_id: int, file: UploadFile = File(...),
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.reupload(db, user, doc_id, file)




# POST /documents/1/submit: DRAFT -> PENDING, emails the managers
@router.post("/{doc_id}/submit")
def submit(doc_id: int, tasks: BackgroundTasks,
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    return service.submit(db, user, doc_id, tasks)




# POST /documents/1/approve: PENDING -> APPROVED (manager only), emails the owner
@router.post("/{doc_id}/approve")
def approve(doc_id: int, tasks: BackgroundTasks,
            user: User = Depends(require("manager")), db: Session = Depends(get_db)):
    # None = no rejection message
    return service.decide(db, user, doc_id, "APPROVED", None, tasks)




# POST /documents/1/reject: PENDING -> REJECTED (manager only), emails the owner
@router.post("/{doc_id}/reject")
def reject(doc_id: int, data: Reject, tasks: BackgroundTasks,
           user: User = Depends(require("manager")), db: Session = Depends(get_db)):
    # data.message must be 5 to 200 characters
    return service.decide(db, user, doc_id, "REJECTED", data.message, tasks)