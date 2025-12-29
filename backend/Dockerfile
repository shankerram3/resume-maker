FROM python:3.11-slim

# Install system dependencies including LaTeX
RUN apt-get update && apt-get install -y \
    texlive-full \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create temp directory for PDFs
RUN mkdir -p /tmp/resume_builder

# Run database initialization on startup
CMD python -m app.init_db && uvicorn app.main:app --host 0.0.0.0 --port 8000
