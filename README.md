# AI-Powered Resume Builder

A smart resume generation system that uses AI to match and optimize your experience bullets based on job descriptions.

## Features

- 📤 **PDF Resume Upload & Extraction** - Upload existing PDF resumes and automatically extract structured data
- 🎯 AI-powered bullet point matching using embeddings
- 📝 Smart resume generation with LaTeX templates
- 🔄 Reusable bullet point library with tagging
- 📊 ATS keyword optimization
- 🎨 Multiple professional templates
- 📈 Application tracking and analytics
- 🚀 Fast PDF generation

## Tech Stack

**Backend:**
- FastAPI (Python 3.11+)
- PostgreSQL with pgvector
- OpenAI API (for embeddings)
- SQLAlchemy ORM
- LaTeX for PDF generation

**Frontend:**
- React 18 with Vite
- TailwindCSS
- Axios for API calls
- React Query for state management

## Quick Start

### Prerequisites

```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install -y postgresql postgresql-contrib texlive-full python3.11 nodejs npm
```

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your settings

# Initialize database
python -m app.init_db

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Setup environment
cp .env.example .env

# Start dev server
npm run dev
```

### Docker Setup (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Access:
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## Project Structure

```
resume-builder/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Config, security
│   │   ├── models/       # Database models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   ├── templates/    # LaTeX templates
│   │   └── main.py       # FastAPI app
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   ├── services/     # API clients
│   │   └── utils/        # Helpers
│   └── package.json
└── docker-compose.yml
```

## API Documentation

Once running, visit http://localhost:8000/docs for interactive API documentation.

## Usage Guide

### 1. Upload Existing Resume (NEW!)

Upload a PDF resume to extract structured information automatically:

```bash
POST /api/upload
Content-Type: multipart/form-data

file: your_resume.pdf
```

The API will:
- Extract text from the PDF using pdfplumber
- Parse the text using AI (OpenAI GPT-4) or fallback to rule-based parsing
- Return structured data including:
  - Contact information (name, email, phone, LinkedIn, GitHub, etc.)
  - Professional summary
  - Work experience with descriptions
  - Education details
  - Skills and certifications
  - Languages

**Features:**
- Supports PDF files up to 10MB
- AI-powered parsing with GPT-4 for accurate extraction
- Fallback to rule-based parsing if OpenAI API key is not provided
- Validates PDF integrity before processing
- Beautiful drag-and-drop upload interface

**Frontend Usage:**
Simply visit the application homepage and drag & drop your PDF resume, or click to browse files.

### 2. Add Your Bullet Points

```bash
POST /api/bullets
{
  "content": "Built scalable FastAPI microservices handling 10K+ req/min",
  "categories": ["backend", "python", "scalability"],
  "metrics": "10K+ req/min"
}
```

### 3. Generate Resume from Job Description

```bash
POST /api/resumes/generate
{
  "job_description": "Senior Backend Engineer - Python, FastAPI, AWS...",
  "template": "modern",
  "max_bullets_per_job": 4
}
```

### 4. Download PDF

```bash
GET /api/resumes/{resume_id}/download
```

## Configuration

### Environment Variables

**Backend (.env):**
```
DATABASE_URL=postgresql://user:pass@localhost:5432/resume_db
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
SECRET_KEY=your_secret_key
REDIS_URL=redis://localhost:6379
```

**Frontend (.env):**
```
VITE_API_URL=http://localhost:8000
```

## Development

### Adding New Features

1. **New API endpoint:** Add to `backend/app/api/`
2. **New model:** Add to `backend/app/models/`
3. **New component:** Add to `frontend/src/components/`

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## Deployment

### Digital Ocean App Platform

1. Fork this repo
2. Connect to Digital Ocean App Platform
3. Set environment variables
4. Deploy!

### AWS / Custom Server

Use the provided `docker-compose.yml` for production:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## Roadmap

- [x] PDF resume upload and extraction
- [x] AI-powered text parsing
- [x] Basic resume generation
- [x] AI-powered bullet matching
- [x] Multiple templates
- [ ] Cover letter generation
- [ ] Chrome extension
- [ ] Application tracking
- [ ] A/B testing analytics
- [ ] Resume editing after extraction
- [ ] Save extracted data to database

## Contributing

Pull requests welcome! Please follow the existing code style.

## License

MIT License - feel free to use for your job search!

## Troubleshooting

**LaTeX errors:** Ensure texlive-full is installed
**Database errors:** Check PostgreSQL is running and credentials are correct
**Port conflicts:** Change ports in docker-compose.yml

## Author

Built by Ram Harikrishnan
- GitHub: [@shankerram3](https://github.com/shankerram3)
- Website: [ramharikrishnan.dev](https://ramharikrishnan.dev)
