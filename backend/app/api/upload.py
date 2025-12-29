from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas.resume import UploadResponse, ExtractedResumeData
from app.services.pdf_extractor import PDFExtractor
from app.services.resume_parser import ResumeParser
from app.core.config import settings

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a PDF resume and extract structured information

    Args:
        file: PDF file uploaded by the user

    Returns:
        Extracted resume data in structured format
    """

    # Validate file extension
    if not file.filename.endswith('.pdf'):
        return UploadResponse(
            success=False,
            message="Invalid file type",
            error="Only PDF files are allowed"
        )

    # Read file content
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading file: {str(e)}")

    # Validate file size
    if len(content) > settings.max_file_size:
        return UploadResponse(
            success=False,
            message="File too large",
            error=f"File size exceeds maximum allowed size of {settings.max_file_size / (1024*1024)}MB"
        )

    # Validate PDF
    if not PDFExtractor.validate_pdf(content):
        return UploadResponse(
            success=False,
            message="Invalid PDF file",
            error="The uploaded file is not a valid PDF or is corrupted"
        )

    # Extract text from PDF
    try:
        extracted_text = PDFExtractor.extract_text(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error extracting text from PDF: {str(e)}")

    if not extracted_text.strip():
        return UploadResponse(
            success=False,
            message="No text found",
            error="No extractable text found in the PDF. The PDF might contain only images."
        )

    # Parse resume data
    try:
        parser = ResumeParser()
        resume_data = parser.parse_resume(extracted_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error parsing resume: {str(e)}")

    return UploadResponse(
        success=True,
        message="Resume uploaded and processed successfully",
        data=resume_data
    )

@router.get("/test")
async def test():
    """Test endpoint to verify API is working"""
    return {"message": "Upload API is working"}
