
# app/utils/file_handler.py is used in app/services/document_service.py.
'''
file_handler.py keeps all the file checking and saving in one place. It does four things:
    1. Allows only certain types (PDF, DOCX, XLSX, images), so someone can't upload an .exe.
    2. Limits the size to 10 MB, so huge files don't fill the disk.
    3. Gives each file a random name, so two files called resume.pdf don't overwrite each other.
    4. Saves it in uploads/ and returns the path. The database stores only that path, not the file itself.
'''

from pathlib import Path   # Path makes working with file paths and folders easy
from uuid import uuid4  # uuid4 generates a random unique ID
from fastapi import HTTPException, UploadFile  # UploadFile is the uploaded file, HTTPException returns errors

# Only these file types can be uploaded
ALLOWED = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"}
MAX_SIZE = 10 * 1024 * 1024   # 10 MB

# Called by upload() and reupload() in document_service.py
def save_file(file: UploadFile) -> str:
    # Get the extension in lowercase (".PDF" becomes ".pdf")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "File type not allowed")

    # Read at most 1 byte over the limit, enough to know if it is too big
    data = file.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(400, "File is larger than 10 MB")

    
    Path("uploads").mkdir(exist_ok=True)  # Create the uploads folder if it doesn't exist
    
    # A random name avoids overwriting files and unsafe user-given names
    path = Path("uploads") / f"{uuid4().hex}{ext}"   # random, safe name
    path.write_bytes(data)

    # This path is stored in the database (documents.file_path)
    return str(path)