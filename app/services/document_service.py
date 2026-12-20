from fastapi import HTTPException  # HTTPException returns an error response to the client
from sqlalchemy import select  # Builds SELECT queries
from app.models import AuditLog, Document, User   # Table models

# Helpers to send email and save uploaded files
from app.utils.email import send_email
from app.utils.file_handler import save_file

# Adds an audit log entry (saved at the next commit)
def log(db, user, action, doc):
    # The file path in the detail keeps a record of older versions
    db.add(AuditLog(user_id=user.id, action=action, detail=f"document {doc.id} v{doc.version}: {doc.file_path}"))



def view(doc):
    """What the API returns (server file path stays private)."""
    # Builds a dictionary from only these fields
    return {k: getattr(doc, k) for k in ("id", "owner_id", "title", "filename", "status", "reject_reason", "version")}



# Fetches a document and checks that this user may see it
def get_doc(db, doc_id, user, lock=False):
    doc = db.get(Document, doc_id, with_for_update=lock)      # lock=True stops two requests changing the same document together

    # Owner sees their own, admin sees all, manager sees others' non-DRAFT ones
    allowed = doc and (doc.owner_id == user.id or user.role == "admin" or (user.role == "manager" and doc.status != "DRAFT"))
    
    # 404 (not 403), so others can't find out which documents exist
    if not allowed:
        raise HTTPException(404, "Document not found")
    return doc



# New upload: status starts as DRAFT
def upload(db, user, title, file):
    # save_file checks type and size, saves the file and returns its path
    doc = Document(owner_id=user.id, title=title, filename=file.filename, file_path=save_file(file))
    db.add(doc)
    
    db.flush() 
    
    log(db, user, "UPLOAD", doc)
    db.commit()
    
    return view(doc)



# Replace a rejected file with a corrected one
def reupload(db, user, doc_id, file):
    doc = get_doc(db, doc_id, user, lock=True)
    
    # Only the owner, and only if the document was rejected
    if doc.owner_id != user.id or doc.status != "REJECTED":
        raise HTTPException(400, "Only your rejected documents can be re-uploaded")
    
    # Point to the new file (the old one stays in uploads/)
    doc.file_path, doc.filename = save_file(file), file.filename
    doc.version = doc.version + 1
    
    doc.status, doc.reject_reason = "DRAFT", None     # Back to DRAFT and clear the old rejection message
    
    log(db, user, "REUPLOAD", doc)
    db.commit()
    
    return view(doc)




# Send a document for approval: DRAFT -> PENDING
def submit(db, user, doc_id, tasks):
    doc = get_doc(db, doc_id, user, lock=True)
    
    if doc.owner_id != user.id or doc.status != "DRAFT":
        raise HTTPException(400, "Only your DRAFT documents can be submitted")
    
    doc.status = "PENDING"
    
    log(db, user, "SUBMIT", doc)
    db.commit()
    # All active managers
    managers = db.scalars(select(User).where(User.role == "manager", User.is_active))
    
    # Emails are sent in the background, after the response
    for m in managers:
        tasks.add_task(send_email, m.email, "Approval needed", f"{user.first_name} submitted '{doc.title}' (ID {doc.id}).")
    return view(doc)




# Approve or reject: status is "APPROVED" or "REJECTED"
def decide(db, manager, doc_id, status, message, tasks):
    doc = get_doc(db, doc_id, manager, lock=True)
    # Only PENDING documents can be decided
    if doc.status != "PENDING":
        raise HTTPException(400, "Document is not pending")
    
    # A manager cannot approve or reject their own document
    if doc.owner_id == manager.id:
        raise HTTPException(403, "You cannot approve your own document")
    
    # message is None when approving
    doc.status, doc.reject_reason = status, message
    log(db, manager, status, doc)
    # Keep the rejection reason in the history too
    if message:
        db.add(AuditLog(user_id=manager.id, action="REJECT_REASON", detail=message))
        
    db.commit()
    # Tell the owner the result by email
    owner = db.get(User, doc.owner_id)
    tasks.add_task(send_email, owner.email, f"Document {status}", f"'{doc.title}' was {status}. {message or ''}")
    return view(doc)