# Quick Start Guide

## Prerequisites

- Docker & Docker Compose installed
- OpenAI API key (required for embeddings and AI features)
- At least 8GB RAM available

## Setup (5 minutes)

### 1. Clone and Navigate

```bash
cd resume-builder
```

### 2. Configure Environment

```bash
# Backend configuration
cp backend/.env.example backend/.env

# Edit backend/.env and add your API key:
# OPENAI_API_KEY=sk-your-key-here
```

### 3. Start Everything

```bash
# Using the quick setup script (recommended)
./setup.sh

# Or manually with docker-compose
docker-compose up -d
```

### 4. Initialize Database (First Time Only)

```bash
# Wait for services to be ready (10-15 seconds)
docker-compose exec backend python -m app.init_db

# Seed with sample bullets based on your experience
docker-compose exec backend python -m app.seed_data
```

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Backend**: http://localhost:8000

## Usage Workflow

### 1. Build Your Bullet Library

Navigate to http://localhost:3000/library and add your experience bullets:

```
Example:
Content: "Built scalable FastAPI microservices handling 10K+ requests/min"
Categories: backend, python, api
Tags: fastapi, redis, postgresql
Metrics: 10K+ req/min, 40% improvement
Impact Score: 8.5
```

**Pro Tips for Bullets:**
- Use STAR format (Situation, Task, Action, Result)
- Include metrics (numbers, percentages, time saved)
- Start with strong action verbs
- Keep under 150 words
- Tag with relevant technologies

### 2. Generate Resume

Go to http://localhost:3000/ and:

1. **Paste Job Description** - Full JD from the posting
2. **Fill Personal Info** - Name, email, LinkedIn, GitHub
3. **Add Experience Entries** - Job titles, companies, dates
4. **Configure Settings**:
   - Bullets per job: 4 (recommended)
   - Auto-select: ON (AI picks best matches)
5. **Click Generate**

The AI will:
- Parse job requirements
- Match your best bullets
- Tailor wording to match keywords
- Calculate ATS score
- Generate professional PDF

### 3. Download & Track

- Download PDF from the result page
- View ATS score and keyword matches
- Track which resume was sent where

## Advanced Features

### Custom Templates

Edit LaTeX templates in `backend/app/templates/latex/`:
- `modern.tex` - Clean, ATS-friendly design
- Add your own with custom styling

### API Usage

Access programmatically via the API (http://localhost:8000/docs):

```python
import requests

# Create bullet
response = requests.post('http://localhost:8000/api/v1/bullets/', json={
    "content": "Your achievement here",
    "categories": ["backend", "python"],
    "impact_score": 8.0
})

# Generate resume
response = requests.post('http://localhost:8000/api/v1/resumes/generate', json={
    "job_description": "Job posting text...",
    "personal_info": {"name": "Your Name", "email": "you@email.com"},
    "experiences": [...]
})
```

### Bulk Import Bullets

Use the bulk endpoint to import many bullets at once:

```bash
curl -X POST http://localhost:8000/api/v1/bullets/bulk \
  -H "Content-Type: application/json" \
  -d '{"bullets": [...]}'
```

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Restart services
docker-compose restart

# Full reset
docker-compose down -v
docker-compose up -d
```

### Database Issues

```bash
# Reinitialize database
docker-compose exec backend python -m app.init_db

# Check database connection
docker-compose exec backend python -c "from app.core.database import engine; print(engine.connect())"
```

### LaTeX/PDF Generation Errors

```bash
# Check LaTeX is installed in container
docker-compose exec backend pdflatex --version

# View PDF generation logs
docker-compose logs backend | grep -i latex
```

### OpenAI API Errors

- Verify your API key is set correctly in `backend/.env`
- Check you have credits available
- Ensure the key has proper permissions

### Frontend Not Loading

```bash
# Check if backend is accessible
curl http://localhost:8000/health

# Restart frontend
docker-compose restart frontend

# Check frontend logs
docker-compose logs frontend
```

## Daily Usage

### Quick Resume Generation

```bash
# 1. Open http://localhost:3000
# 2. Paste job description
# 3. Generate
# 4. Download PDF
# Total time: 2-3 minutes
```

### Update Your Bullets

Keep your bullet library fresh:
- Add new projects/achievements weekly
- Update metrics as they improve
- Archive outdated experience

### Track Applications

The system tracks which bullets work best:
- `times_used` counter shows popular bullets
- `last_used` helps you rotate content
- High-scoring bullets appear first

## Best Practices

### For ADHD-Friendly Workflow

1. **Templates**: Save common info as defaults
2. **Keyboard Shortcuts**: Use Tab to navigate forms
3. **Quick Save**: Generate resume, download immediately
4. **Batch Processing**: Add multiple bullets at once
5. **Visual Feedback**: Watch for ATS score indicators

### Resume Optimization

- **ATS Score > 75%**: Good chance of passing filters
- **Keyword Density 2-4%**: Optimal for most systems
- **Bullet Count**: 4-5 per job for best results
- **Length**: Keep to 1 page for < 10 years experience

### Job Application Strategy

1. Generate custom resume per application
2. Note which version you sent where
3. Track response rates by template/content
4. Iterate based on what works

## Customization

### Your Profile

Edit your default info so it's pre-filled:

```python
# In backend, create a UserProfile
POST /api/v1/profiles/
{
  "name": "Ram Harikrishnan",
  "email": "ram@example.com",
  "github": "https://github.com/shankerram3",
  "education": [...],
  "technical_skills": ["Python", "React", ...]
}
```

### Resume Templates

Add more templates in `backend/app/templates/latex/`:
1. Copy `modern.tex`
2. Modify styling
3. Save as `yourname.tex`
4. Select in UI dropdown

## Deployment

### For Personal Use

Use Docker Compose locally or on a home server:

```bash
# Clone on your server
git clone [your-repo]
cd resume-builder

# Configure
cp backend/.env.example backend/.env
# Add your API key

# Start
docker-compose up -d
```

### For Public Access

Deploy to:
- **Digital Ocean App Platform**: Connect repo, auto-deploy
- **AWS ECS**: Use provided docker-compose
- **Fly.io**: Single command deployment
- **Railway**: GitHub integration

## Support

- **Issues**: Check logs first (`docker-compose logs`)
- **Questions**: Open GitHub issue
- **Updates**: Pull latest and restart

## What's Next?

After getting comfortable:
1. Add cover letter generation
2. Implement application tracking
3. Build analytics dashboard
4. Create Chrome extension for job boards
5. Add LinkedIn profile scraping

Happy job hunting! 🚀
