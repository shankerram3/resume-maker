# Quick Start Guide - PDF Upload Feature

Get started with the PDF resume upload and extraction feature in under 5 minutes!

## Option 1: Using Docker (Recommended)

### Prerequisites
- Docker and Docker Compose installed

### Steps

1. Clone the repository:
```bash
git clone <your-repo-url>
cd resume-maker
```

2. Create environment file (optional - for AI parsing):
```bash
cp backend/.env.example backend/.env
# Edit backend/.env and add your OpenAI API key
```

3. Start the application:
```bash
docker-compose up -d
```

4. Access the application:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

5. Upload your resume:
- Open http://localhost:5173 in your browser
- Drag and drop your PDF resume or click to browse
- Click "Extract Resume Data"
- View the extracted information!

## Option 2: Manual Setup

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file (optional)
cp .env.example .env
# Edit .env to add your OpenAI API key (optional)

# Start the backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup (in a new terminal)

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Visit http://localhost:5173 to use the application!

## Testing the API Directly

You can also test the upload endpoint directly using curl:

```bash
curl -X POST "http://localhost:8000/api/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/resume.pdf"
```

Or visit http://localhost:8000/docs for the interactive API documentation.

## Features

The PDF upload feature will extract:
- Contact information (name, email, phone, social links)
- Professional summary
- Work experience with job descriptions
- Education history
- Skills
- Certifications
- Languages

## AI vs Rule-based Parsing

- **With OpenAI API Key**: Uses GPT-4 for intelligent parsing of resume content. More accurate and comprehensive.
- **Without API Key**: Uses fallback rule-based parsing. Extracts basic information like email, phone, and skills.

## Troubleshooting

**Backend won't start:**
- Make sure Python 3.11+ is installed
- Check that port 8000 is not in use

**Frontend won't start:**
- Make sure Node.js 18+ is installed
- Delete node_modules and run `npm install` again
- Check that port 5173 is not in use

**Upload fails:**
- Ensure the PDF file is under 10MB
- Make sure the PDF contains extractable text (not just images)
- Check backend logs for error details

**No data extracted:**
- The PDF might contain only images. Try a text-based PDF.
- If using rule-based parsing, results may be limited. Consider adding an OpenAI API key.

## Next Steps

After extracting your resume data, you can:
1. Review the extracted information
2. Edit and refine the data (coming soon)
3. Save to database for future use (coming soon)
4. Generate optimized resumes for specific job postings

## Support

For issues or questions:
- Check the main README.md
- Visit http://localhost:8000/docs for API documentation
- Open an issue on GitHub
