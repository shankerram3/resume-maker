from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.models import BulletPoint
from app.schemas.schemas import (
    BulletPointCreate,
    BulletPointUpdate,
    BulletPointResponse,
    BulkBulletCreate,
    BulkBulletResponse
)
from app.services.embedding_service import embedding_service

router = APIRouter(prefix="/bullets", tags=["bullets"])


@router.post("/", response_model=BulletPointResponse, status_code=201)
async def create_bullet(
    bullet: BulletPointCreate,
    db: Session = Depends(get_db)
):
    """Create a new bullet point with embedding"""
    # Generate embedding
    embedding = await embedding_service.generate_embedding(bullet.content)
    
    # Create bullet point
    db_bullet = BulletPoint(
        content=bullet.content,
        categories=bullet.categories,
        tags=bullet.tags,
        metrics=bullet.metrics,
        impact_score=bullet.impact_score,
        embedding=embedding,
        source_job_description=bullet.source_job_description,
        original_content=bullet.content
    )
    
    db.add(db_bullet)
    db.commit()
    db.refresh(db_bullet)
    
    return db_bullet


@router.post("/bulk", response_model=BulkBulletResponse)
async def create_bullets_bulk(
    bulk_data: BulkBulletCreate,
    db: Session = Depends(get_db)
):
    """Create multiple bullet points at once"""
    created_ids = []
    failed = 0
    
    # Generate embeddings in batch
    contents = [b.content for b in bulk_data.bullets]
    embeddings = await embedding_service.generate_embeddings_batch(contents)
    
    for bullet_data, embedding in zip(bulk_data.bullets, embeddings):
        try:
            db_bullet = BulletPoint(
                content=bullet_data.content,
                categories=bullet_data.categories,
                tags=bullet_data.tags,
                metrics=bullet_data.metrics,
                impact_score=bullet_data.impact_score,
                embedding=embedding,
                source_job_description=bullet_data.source_job_description,
                original_content=bullet_data.content
            )
            db.add(db_bullet)
            db.commit()
            db.refresh(db_bullet)
            created_ids.append(db_bullet.id)
        except Exception as e:
            print(f"Failed to create bullet: {e}")
            failed += 1
            db.rollback()
    
    return BulkBulletResponse(
        created=len(created_ids),
        failed=failed,
        bullet_ids=created_ids
    )


@router.get("/", response_model=List[BulletPointResponse])
def list_bullets(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    categories: Optional[List[str]] = Query(None),
    tags: Optional[List[str]] = Query(None),
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List bullet points with optional filtering"""
    query = db.query(BulletPoint)
    
    # Filter by categories
    if categories:
        query = query.filter(BulletPoint.categories.overlap(categories))
    
    # Filter by tags
    if tags:
        query = query.filter(BulletPoint.tags.overlap(tags))
    
    # Search in content
    if search:
        query = query.filter(BulletPoint.content.ilike(f"%{search}%"))
    
    # Order by times_used (most used first)
    query = query.order_by(BulletPoint.times_used.desc())
    
    bullets = query.offset(skip).limit(limit).all()
    return bullets


@router.get("/{bullet_id}", response_model=BulletPointResponse)
def get_bullet(
    bullet_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific bullet point"""
    bullet = db.query(BulletPoint).filter(BulletPoint.id == bullet_id).first()
    if not bullet:
        raise HTTPException(status_code=404, detail="Bullet point not found")
    return bullet


@router.patch("/{bullet_id}", response_model=BulletPointResponse)
async def update_bullet(
    bullet_id: int,
    bullet_update: BulletPointUpdate,
    db: Session = Depends(get_db)
):
    """Update a bullet point"""
    bullet = db.query(BulletPoint).filter(BulletPoint.id == bullet_id).first()
    if not bullet:
        raise HTTPException(status_code=404, detail="Bullet point not found")
    
    # Update fields
    update_data = bullet_update.model_dump(exclude_unset=True)
    
    # If content changed, regenerate embedding
    if "content" in update_data:
        embedding = await embedding_service.generate_embedding(update_data["content"])
        update_data["embedding"] = embedding
        update_data["version"] = bullet.version + 1
    
    for field, value in update_data.items():
        setattr(bullet, field, value)
    
    db.commit()
    db.refresh(bullet)
    
    return bullet


@router.delete("/{bullet_id}", status_code=204)
def delete_bullet(
    bullet_id: int,
    db: Session = Depends(get_db)
):
    """Delete a bullet point"""
    bullet = db.query(BulletPoint).filter(BulletPoint.id == bullet_id).first()
    if not bullet:
        raise HTTPException(status_code=404, detail="Bullet point not found")
    
    db.delete(bullet)
    db.commit()
    return None


@router.get("/categories/list", response_model=List[str])
def list_categories(db: Session = Depends(get_db)):
    """Get all unique categories"""
    from sqlalchemy import func
    
    # Get all categories (flattened)
    categories = db.query(
        func.unnest(BulletPoint.categories).label("category")
    ).distinct().all()
    
    return [cat[0] for cat in categories if cat[0]]


@router.get("/tags/list", response_model=List[str])
def list_tags(db: Session = Depends(get_db)):
    """Get all unique tags"""
    from sqlalchemy import func
    
    tags = db.query(
        func.unnest(BulletPoint.tags).label("tag")
    ).distinct().all()
    
    return [tag[0] for tag in tags if tag[0]]
