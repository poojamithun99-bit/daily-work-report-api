from fastapi import (
    FastAPI,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    Header
)
from sqlalchemy.orm import Session
from sqlalchemy import text
from fastapi.responses import FileResponse
from datetime import date
from pathlib import Path
import magic
import uuid
import zipfile
import io
import os

from database import SessionLocal, engine, Base
from models import Report, ReportFile


# Create FastAPI application
app = FastAPI(
    title="Report Submission & File Safety API"
)


# Create database tables
Base.metadata.create_all(bind=engine)


# Upload folder
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# File size limits
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_TOTAL_SIZE = 30 * 1024 * 1024


# Allowed file extensions
ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".pdf",
    ".doc",
    ".docx"
}


# Database connection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Demo user identification.
# Replace this with your team's real authentication system.
def get_user_id(x_user_id: str = Header(...)):
    return x_user_id


# Check file content
def check_file_type(content: bytes, extension: str):

    detected_type = magic.from_buffer(
        content,
        mime=True
    )

    allowed_types = {
        ".jpg": ["image/jpeg"],
        ".jpeg": ["image/jpeg"],
        ".png": ["image/png"],
        ".gif": ["image/gif"],
        ".pdf": ["application/pdf"],
        ".doc": ["application/msword"],
        ".docx": [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ]
    }

    if extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                valid_docx = (
                    "[Content_Types].xml" in archive.namelist()
                    and "word/document.xml" in archive.namelist()
                )
            if not valid_docx:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid DOCX file content"
                )
            return
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=400,
                detail="Invalid DOCX file"
            )

    if detected_type not in allowed_types.get(extension, []):
        raise HTTPException(
            status_code=400,
            detail="File content does not match its extension"
        )


# Database test
@app.get("/database-test")
def database_test(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "message": "Database connected successfully"
    }


# POST: Submit report with optional files
@app.post("/reports")
async def submit_report(
    work_date: date = Form(...),
    description: str = Form(...),
    files: list[UploadFile] | None = File(default=None),
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):

    if len(description.strip()) < 10:
        raise HTTPException(
            status_code=400,
            detail="Description must contain at least 10 characters"
        )

    report = Report(
        user_id=user_id,
        work_date=work_date,
        description=description
    )

    saved_paths = []

    try:
        db.add(report)
        db.flush()

        total_size = 0

        for uploaded_file in files or []:

            original_name = Path(
                uploaded_file.filename or ""
            ).name

            extension = Path(original_name).suffix.lower()

            if extension not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail="File extension is not allowed"
                )

            content = await uploaded_file.read()

            file_size = len(content)

            if file_size == 0:
                raise HTTPException(
                    status_code=400,
                    detail="Empty files are not allowed"
                )

            if file_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail="Each file must be 10 MB or smaller"
                )

            total_size += file_size

            if total_size > MAX_TOTAL_SIZE:
                raise HTTPException(
                    status_code=400,
                    detail="Total upload size must not exceed 30 MB"
                )

            check_file_type(content, extension)

            stored_name = f"{uuid.uuid4().hex}{extension}"
            file_path = UPLOAD_DIR / stored_name

            with open(file_path, "wb") as output:
                output.write(content)

            saved_paths.append(file_path)

            report_file = ReportFile(
                report_id=report.id,
                file_name=original_name,
                file_path=str(file_path),
                file_type=extension
            )

            db.add(report_file)

        db.commit()
        db.refresh(report)

        return {
            "message": "Report submitted successfully",
            "report_id": report.id,
            "user_id": report.user_id,
            "work_date": str(report.work_date),
            "description": report.description,
            "files": [
                {
                    "file_name": item.file_name,
                    "file_type": item.file_type
                }
                for item in report.files
            ]
        }

    except Exception:
        db.rollback()

        for path in saved_paths:
            if path.exists():
                path.unlink()

        raise


# GET: Retrieve report details
@app.get("/reports/{report_id}")
def get_report(
    report_id: int,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):

    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == user_id
    ).first()

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return {
        "report_id": report.id,
        "user_id": report.user_id,
        "work_date": str(report.work_date),
        "description": report.description,
        "files": [
            {
                "file_id": item.id,
                "file_name": item.file_name,
                "file_type": item.file_type
            }
            for item in report.files
        ]
    }


# GET: Retrieve uploaded file
@app.get("/files/{file_id}")
def get_file(
    file_id: int,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db)
):

    uploaded_file = db.query(ReportFile).join(
        Report,
        ReportFile.report_id == Report.id
    ).filter(
        ReportFile.id == file_id,
        Report.user_id == user_id
    ).first()

    if not uploaded_file:
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    file_path = Path(uploaded_file.file_path)

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Stored file not found"
        )

    return FileResponse(
        path=str(file_path),
        filename=uploaded_file.file_name
    )