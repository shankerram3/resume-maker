# Production Deployment Guide

## Deployment Options

### Option 1: Digital Ocean App Platform (Recommended for You)

**Why**: You already have H100 GPU access, easy integration, affordable

**Steps:**

1. **Create App**:
   ```bash
   # Push to GitHub
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin [your-repo]
   git push -u origin main
   ```

2. **Connect to DO**:
   - Go to Digital Ocean App Platform
   - Create New App → Connect GitHub
   - Select `resume-builder` repo

3. **Configure Services**:
   
   **Backend Service**:
   - Build Command: `pip install -r backend/requirements.txt`
   - Run Command: `cd backend && python -m app.init_db && uvicorn app.main:app --host 0.0.0.0 --port 8000`
   - Environment Variables:
     - `DATABASE_URL`: (use DO managed PostgreSQL)
     - `OPENAI_API_KEY`: your-key
     - `SECRET_KEY`: generate-strong-key
   
   **Frontend Service**:
   - Build Command: `cd frontend && npm install && npm run build`
   - Run Command: `cd frontend && npm run preview`
   - Environment Variables:
     - `VITE_API_URL`: https://your-backend-url.ondigitalocean.app
   
   **Database** (Managed PostgreSQL):
   - Add PostgreSQL database
   - Enable pgvector extension (via console)
   - Connect to backend via DATABASE_URL

4. **Deploy**:
   - Click Deploy
   - Wait 5-10 minutes
   - Access via provided URLs

**Cost**: ~$25-30/month for basic + database

### Option 2: AWS (Free Tier Eligible)

**Using**: ECS Fargate + RDS PostgreSQL

1. **Setup RDS**:
   ```bash
   aws rds create-db-instance \
     --db-instance-identifier resume-db \
     --db-instance-class db.t3.micro \
     --engine postgres \
     --master-username postgres \
     --master-user-password [password] \
     --allocated-storage 20
   ```

2. **Push Docker Images**:
   ```bash
   # Build and push
   docker build -t resume-backend ./backend
   docker tag resume-backend:latest [your-ecr-url]/resume-backend:latest
   docker push [your-ecr-url]/resume-backend:latest
   
   docker build -t resume-frontend ./frontend
   docker tag resume-frontend:latest [your-ecr-url]/resume-frontend:latest
   docker push [your-ecr-url]/resume-frontend:latest
   ```

3. **Create ECS Service**:
   - Use task definitions from repo
   - Configure load balancer
   - Set environment variables

**Cost**: Free tier eligible for 12 months, then ~$20/month

### Option 3: Self-Hosted on Home Server

**Why**: You already have HP business computers

1. **Setup Server**:
   ```bash
   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   
   # Install Docker Compose
   sudo apt install docker-compose-plugin
   ```

2. **Clone and Configure**:
   ```bash
   git clone [your-repo]
   cd resume-builder
   
   # Setup environment
   cp backend/.env.example backend/.env
   # Edit with your keys
   
   # Start services
   docker-compose up -d
   ```

3. **Expose with Cloudflare Tunnel** (you already know this):
   ```bash
   # Install cloudflared
   wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
   sudo dpkg -i cloudflared-linux-amd64.deb
   
   # Authenticate
   cloudflared tunnel login
   
   # Create tunnel
   cloudflared tunnel create resume-builder
   
   # Configure
   cat > ~/.cloudflared/config.yml << EOF
   tunnel: resume-builder
   credentials-file: /home/$(whoami)/.cloudflared/[tunnel-id].json
   
   ingress:
     - hostname: resumes.ramharikrishnan.dev
       service: http://localhost:3000
     - hostname: api-resumes.ramharikrishnan.dev
       service: http://localhost:8000
     - service: http_status:404
   EOF
   
   # Run tunnel
   cloudflared tunnel run resume-builder
   ```

**Cost**: $0 (uses your hardware + Cloudflare free tier)

### Option 4: Fly.io (Fastest Deploy)

1. **Install Fly CLI**:
   ```bash
   curl -L https://fly.io/install.sh | sh
   fly auth login
   ```

2. **Deploy Backend**:
   ```bash
   cd backend
   fly launch --name resume-backend
   fly secrets set OPENAI_API_KEY=[your-key]
   fly deploy
   ```

3. **Deploy Frontend**:
   ```bash
   cd frontend
   fly launch --name resume-frontend
   fly deploy
   ```

**Cost**: Free tier available, then ~$5-10/month

## Production Checklist

### Security

- [ ] Change SECRET_KEY to strong random value
- [ ] Enable HTTPS (auto with DO/Fly.io)
- [ ] Set secure CORS origins
- [ ] Use environment variables for all secrets
- [ ] Enable rate limiting on API
- [ ] Set up database backups

### Performance

- [ ] Enable Redis caching
- [ ] Set up CDN for static assets
- [ ] Configure database connection pooling
- [ ] Enable gzip compression
- [ ] Set up monitoring (Sentry/New Relic)

### Monitoring

```python
# Add to backend/requirements.txt
sentry-sdk[fastapi]

# Add to backend/app/main.py
import sentry_sdk

sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=1.0,
)
```

### Backup Strategy

```bash
# Automated daily backups
0 2 * * * docker exec resume_db pg_dump -U postgres resume_db > /backups/resume_$(date +\%Y\%m\%d).sql
```

## Environment Variables

### Backend Production

```env
DATABASE_URL=postgresql://user:pass@host:5432/resume_db
OPENAI_API_KEY=sk-proj-...
SECRET_KEY=[generate-with-openssl-rand-hex-32]
REDIS_URL=redis://redis-host:6379
CORS_ORIGINS=https://resumes.ramharikrishnan.dev
DEBUG=False
LATEX_COMPILER=pdflatex
```

### Frontend Production

```env
VITE_API_URL=https://api-resumes.ramharikrishnan.dev
```

## CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to Digital Ocean
        uses: digitalocean/app_action@v1.1.5
        with:
          app_name: resume-builder
          token: ${{ secrets.DIGITALOCEAN_ACCESS_TOKEN }}
```

## Scaling Considerations

### When to Scale

- **Users**: 100+ concurrent users
- **Resumes**: 1000+ generated/day
- **Response Time**: > 2 seconds

### Scaling Strategy

1. **Database**: 
   - Add read replicas
   - Enable connection pooling
   - Implement query caching

2. **Backend**:
   - Horizontal scaling (more containers)
   - Add load balancer
   - Implement job queue for PDF generation

3. **Frontend**:
   - Use CDN (Cloudflare)
   - Enable static asset caching
   - Implement service worker

## Maintenance

### Regular Tasks

**Weekly**:
- Check error logs
- Review API usage
- Monitor disk space
- Update dependencies

**Monthly**:
- Security updates
- Database optimization
- Performance review
- Backup verification

### Health Monitoring

```bash
# Add health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": check_db(),
        "redis": check_redis(),
        "latex": check_latex()
    }
```

### Log Management

```python
# Configure structured logging
import logging
from pythonjsonlogger import jsonlogger

logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
logging.getLogger().addHandler(logHandler)
```

## Domain Setup

### Using Your Domain (ramharikrishnan.dev)

1. **Add DNS Records**:
   ```
   A     resumes       [your-server-ip]
   A     api-resumes   [your-server-ip]
   ```

2. **SSL Certificate** (with Let's Encrypt):
   ```bash
   sudo apt install certbot
   sudo certbot --nginx -d resumes.ramharikrishnan.dev -d api-resumes.ramharikrishnan.dev
   ```

3. **Nginx Configuration**:
   ```nginx
   # /etc/nginx/sites-available/resume-builder
   server {
       listen 443 ssl;
       server_name resumes.ramharikrishnan.dev;
       
       ssl_certificate /etc/letsencrypt/live/resumes.ramharikrishnan.dev/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/resumes.ramharikrishnan.dev/privkey.pem;
       
       location / {
           proxy_pass http://localhost:3000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

## Cost Optimization

### Current Setup Costs

| Provider | Service | Monthly Cost |
|----------|---------|--------------|
| DO | App Platform (Basic) | $12 |
| DO | Managed PostgreSQL | $15 |
| DO | Redis | $7 |
| OpenAI | API Usage (~1000 resumes) | ~$5 |
| **Total** | | **~$39/month** |

### Free Tier Options

| Provider | Free Tier | Limits |
|----------|-----------|--------|
| Fly.io | 3 VMs | 256MB RAM each |
| Railway | $5 credit/month | Good for side projects |
| Render | Free tier | Auto-sleep after 15min |
| Supabase | 500MB DB | Good for testing |

## Recommended Setup for You

Given your situation (graduating soon, budget-conscious):

1. **Phase 1** (Now - 3 months): Self-host on HP computers
   - $0/month
   - Full control
   - Good for portfolio

2. **Phase 2** (After job): Move to Digital Ocean
   - ~$40/month
   - Professional setup
   - Easy to maintain

3. **Phase 3** (If popular): Scale on AWS
   - Pay as you grow
   - Enterprise-ready

## Support

Need help deploying? Common issues:

- **pgvector**: Ensure extension is enabled in PostgreSQL
- **LaTeX**: Full texlive install can be slow, use texlive-base for faster builds
- **Memory**: Backend needs 512MB+ for PDF generation
- **API Keys**: Rotate regularly for security

Good luck with deployment! 🚀
