from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from core.database import get_db
from core.dependencies import require_role
from models.user import User, UserRole
from models.review import Review, ReviewStatus
from pydantic import BaseModel
import uuid

router = APIRouter(prefix="/admin", tags=["admin"])

class RoleUpdate(BaseModel):
    role: UserRole

@router.get("/users")
async def get_all_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    # FIX: Added pagination parameters to improve performance with large datasets
    skip: int = 0,
    limit: int = 100
):
    # FIX: Implemented pagination in the query to limit the number of records fetched
    result = await db.execute(select(User).order_by(User.created_at.desc()).offset(skip).limit(limit))
    users = result.scalars().all()
    return {"users": [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.value,
            "is_active": u.is_active,
            "google_user": u.google_id is not None,
            "created_at": u.created_at,
        }
        for u in users
    ]}

@router.get("/reviews")
async def get_all_reviews(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    # FIX: Added pagination parameters to improve performance with large datasets
    skip: int = 0,
    limit: int = 100
):
    # FIX: Implemented pagination in the query to limit the number of records fetched
    result = await db.execute(
        select(Review).order_by(Review.created_at.desc()).offset(skip).limit(limit)
    )
    reviews = result.scalars().all()
    return {"reviews": [
        {
            "id": str(r.id),
            "user_id": str(r.user_id),
            "language": r.language,
            "status": r.status.value,
            "overall_score": r.overall_score,
            "total_cost_usd": r.total_cost_usd,
            "pr_url": r.pr_url,
            "created_at": r.created_at,
        }
        for r in reviews
    ]}

@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    total_users = (await db.execute(select(func.count(User.id)))).scalar()
    total_reviews = (await db.execute(select(func.count(Review.id)))).scalar()
    total_cost = (await db.execute(
        select(func.sum(Review.total_cost_usd)).where(Review.total_cost_usd.isnot(None))
    )).scalar() or 0.0
    avg_score = (await db.execute(
        select(func.avg(Review.overall_score)).where(Review.overall_score.isnot(None))
    )).scalar() or 0.0

    status_counts = (await db.execute(
        select(Review.status, func.count(Review.id)).group_by(Review.status)
    )).all()

    return {
        "total_users": total_users,
        "total_reviews": total_reviews,
        "total_cost_usd": round(total_cost, 4),
        "avg_overall_score": round(avg_score, 1),
        "reviews_by_status": {row[0].value: row[1] for row in status_counts}
    }

@router.patch("/users/{user_id}/role")
async def update_role(
    user_id: uuid.UUID,
    body: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot change your own role")
    user.role = body.role
    await db.commit()
    return {"message": "Role updated", "new_role": body.role.value}