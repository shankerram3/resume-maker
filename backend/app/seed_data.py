"""
Seed database with sample bullet points based on Ram's experience
Run with: python -m app.seed_data
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from app.core.database import SessionLocal
from app.models.models import BulletPoint
from app.services.embedding_service import embedding_service


SAMPLE_BULLETS = [
    {
        "content": "Built scalable FastAPI microservices handling 10K+ requests/min with Redis caching and PostgreSQL, reducing response time by 40%",
        "categories": ["backend", "python", "api"],
        "tags": ["fastapi", "redis", "postgresql", "scalability"],
        "metrics": "10K+ req/min, 40% faster",
        "impact_score": 8.5
    },
    {
        "content": "Developed multilingual chatbot using GPT-4 and LangChain, supporting 5+ languages with 95% accuracy in water conservation domain",
        "categories": ["ai", "nlp", "python"],
        "tags": ["gpt4", "langchain", "chatbot"],
        "metrics": "95% accuracy, 5+ languages",
        "impact_score": 9.0
    },
    {
        "content": "Won 1st place at Meta AI/AMD/PyTorch Synthetic Data Hackathon by implementing advanced GRPO fine-tuning for LLMs with custom reward engineering",
        "categories": ["ai", "ml", "python"],
        "tags": ["pytorch", "llm", "reinforcement-learning"],
        "metrics": "1st place winner",
        "impact_score": 9.5
    },
    {
        "content": "Contributed to Meta's PyTorch OpenEnv project, implementing key features for reinforcement learning environment management",
        "categories": ["open-source", "python", "ml"],
        "tags": ["pytorch", "rl", "meta"],
        "metrics": "Open source contribution",
        "impact_score": 7.5
    },
    {
        "content": "Designed and deployed production-ready GraphRAG system for startup intelligence analysis with JWT authentication, Redis caching, and Prometheus monitoring",
        "categories": ["backend", "ai", "devops"],
        "tags": ["graphrag", "redis", "prometheus", "jwt"],
        "metrics": "Production system",
        "impact_score": 8.0
    },
    {
        "content": "Built wildfire control RL agent reaching Final Four in competition using Llama 3.2 and LoRA fine-tuning techniques",
        "categories": ["ai", "ml", "competition"],
        "tags": ["reinforcement-learning", "llama", "lora"],
        "metrics": "Final Four placement",
        "impact_score": 8.5
    },
    {
        "content": "Implemented Neo4j-Kafka-Kubernetes data pipeline for CSE 511 project, processing real-time graph analytics at scale",
        "categories": ["backend", "data-engineering", "devops"],
        "tags": ["neo4j", "kafka", "kubernetes"],
        "metrics": "Real-time processing",
        "impact_score": 7.0
    },
    {
        "content": "Developed decentralized Identity and Access Management system using Ethereum smart contracts and Verifiable Credentials",
        "categories": ["blockchain", "backend", "security"],
        "tags": ["ethereum", "smart-contracts", "iam"],
        "metrics": "Decentralized IAM",
        "impact_score": 8.0
    },
    {
        "content": "Created interactive React visualizations for algorithm concepts including Ford-Fulkerson and splay trees, improving student comprehension",
        "categories": ["frontend", "education", "algorithms"],
        "tags": ["react", "visualization", "teaching"],
        "metrics": "Educational tools",
        "impact_score": 6.5
    },
    {
        "content": "Set up home server infrastructure with HP business computers, Cloudflare tunneling, and secure external access for self-hosted applications",
        "categories": ["devops", "networking", "infrastructure"],
        "tags": ["self-hosting", "cloudflare", "security"],
        "metrics": "Home lab setup",
        "impact_score": 6.0
    },
    {
        "content": "Designed full-stack application architecture using React, TypeScript, and TailwindCSS for responsive UI with 95%+ Lighthouse scores",
        "categories": ["frontend", "fullstack", "ui"],
        "tags": ["react", "typescript", "tailwindcss"],
        "metrics": "95%+ Lighthouse",
        "impact_score": 7.0
    },
    {
        "content": "Implemented comprehensive test suite with pytest achieving 90%+ code coverage and CI/CD pipeline with GitHub Actions",
        "categories": ["backend", "testing", "devops"],
        "tags": ["pytest", "ci-cd", "github-actions"],
        "metrics": "90%+ coverage",
        "impact_score": 7.5
    },
    {
        "content": "Optimized database queries reducing load time by 60% through indexing strategy and query optimization in PostgreSQL",
        "categories": ["backend", "database", "performance"],
        "tags": ["postgresql", "optimization", "indexing"],
        "metrics": "60% faster",
        "impact_score": 8.0
    },
    {
        "content": "Mentored 3 junior developers in best practices for Python development, code review, and agile methodologies",
        "categories": ["leadership", "mentorship"],
        "tags": ["python", "mentoring", "agile"],
        "metrics": "3 mentees",
        "impact_score": 7.0
    },
    {
        "content": "Architected microservices communication layer using gRPC and Protocol Buffers, improving inter-service latency by 50%",
        "categories": ["backend", "architecture", "performance"],
        "tags": ["grpc", "protobuf", "microservices"],
        "metrics": "50% latency reduction",
        "impact_score": 8.5
    }
]


async def seed_database():
    """Seed database with sample bullets"""
    db = SessionLocal()
    
    try:
        print("🌱 Seeding database with sample bullet points...")
        
        # Check if bullets already exist
        existing_count = db.query(BulletPoint).count()
        if existing_count > 0:
            print(f"⚠️  Database already has {existing_count} bullets.")
            response = input("Do you want to add more? (y/N): ")
            if response.lower() != 'y':
                print("Cancelled.")
                return
        
        created_count = 0
        
        for bullet_data in SAMPLE_BULLETS:
            # Generate embedding
            print(f"Generating embedding for: {bullet_data['content'][:50]}...")
            embedding = await embedding_service.generate_embedding(bullet_data['content'])
            
            # Create bullet point
            bullet = BulletPoint(
                content=bullet_data['content'],
                categories=bullet_data['categories'],
                tags=bullet_data['tags'],
                metrics=bullet_data['metrics'],
                impact_score=bullet_data['impact_score'],
                embedding=embedding,
                original_content=bullet_data['content']
            )
            
            db.add(bullet)
            created_count += 1
        
        db.commit()
        
        print(f"\n✅ Successfully added {created_count} bullet points!")
        print(f"📊 Total bullets in database: {db.query(BulletPoint).count()}")
        print("\n💡 You can now:")
        print("   1. View these bullets at http://localhost:3000/library")
        print("   2. Use them to generate resumes")
        print("   3. Add more bullets via the UI")
        
    except Exception as e:
        print(f"❌ Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(seed_database())
