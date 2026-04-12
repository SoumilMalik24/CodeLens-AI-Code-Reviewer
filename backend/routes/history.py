from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from models.review import Review, ReviewFinding
from fastapi import HTTPException  # FIX: Moved import to the top for better organization and to follow PEP8 guidelines
import uuid  # FIX: Moved import to the top for better organization and to follow PEP8 guidelines

router = APIRouter(prefix="/history", tags=["history"])

@router.get("/")
async def get_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # FIX: Added try-except block to handle potential database execution errors
    try:
        result = await db.execute(
            select(Review)
            .where(Review.user_id == current_user.id)
            .order_by(Review.created_at.desc())
            .limit(20)
        )
        reviews = result.scalars().all()
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

    return {"history": [
        {
            "id": str(r.id),
            "language": r.language,
            "status": r.status.value,
            "overall_score": r.overall_score,
            "bug_score": r.bug_score,
            "security_score": r.security_score,
            "performance_score": r.performance_score,
            "bestpractice_score": r.bestpractice_score,
            "pr_url": r.pr_url,
            "total_cost_usd": r.total_cost_usd,
            "created_at": r.created_at,
            "completed_at": r.completed_at,
        }
        for r in reviews
    ]}

@router.get("/{review_id}")
async def get_review_detail(
    review_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # FIX: Added try-except block to handle potential UUID conversion and database errors
    try:
        review = await db.get(Review, uuid.UUID(review_id))
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        if review.user_id != current_user.id and current_user.role.value != "admin":
            raise HTTPException(status_code=403, detail="Access denied")

        findings_result = await db.execute(
            select(ReviewFinding).where(ReviewFinding.review_id == review.id)
        )
        findings = findings_result.scalars().all()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid review ID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")

    return {
        "review": {
            "id": str(review.id),
            "language": review.language,
            "status": review.status.value,
            "overall_score": review.overall_score,
            "bug_score": review.bug_score,
            "security_score": review.security_score,
            "performance_score": review.performance_score,
            "bestpractice_score": review.bestpractice_score,
            "pr_url": review.pr_url,
            "total_cost_usd": review.total_cost_usd,
            "total_tokens_used": review.total_tokens_used,
            "created_at": review.created_at,
            "completed_at": review.completed_at,
        },
        "findings": [
            {
                "id": str(f.id),
                "category": f.category.value,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "line_number": f.line_number,
                "fix_suggestion": f.fix_suggestion,
                "user_feedback": f.user_feedback,
            }
            for f in findings
        ]
    }