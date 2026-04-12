import uuid
from uuid import UUID
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from models.review import Review, ReviewFinding, ReviewStatus, IssueCategory, IssueSeverity
from agents.crew import run_code_review
from agents.tools import detect_language
from services.github_service import GitHubService
from services.tasks import run_repo_review_task

router = APIRouter(prefix="/review", tags=["review"])

class CodeReviewRequest(BaseModel):
    code: str
    language: Optional[str] = None

class RepoReviewRequest(BaseModel):
    repo_url: str
    problem: Optional[str] = None

class FeedbackRequest(BaseModel):
    finding_id: str
    feedback: str  # "helpful" or "not_helpful"


# ── Single code snippet review ──
@router.post("/code")
async def review_code(
    body: CodeReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    language = body.language or detect_language(body.code)

    review = Review(
        user_id=current_user.id,
        code_snippet=body.code,
        language=language,
        status=ReviewStatus.RUNNING
    )
    db.add(review)
    await db.flush()
    review_id = review.id
    await db.commit()

    try:
        results = await run_code_review(body.code, language)

        category_map = {
            "bug": IssueCategory.BUG,
            "security": IssueCategory.SECURITY,
            "performance": IssueCategory.PERFORMANCE,
            "best_practice": IssueCategory.BEST_PRACTICE
        }

        for category_key, category_enum in category_map.items():
            for issue in (results.get(category_key) or {}).get("issues", []):
                severity_str = issue.get("severity", "info").upper()
                try:
                    severity = IssueSeverity[severity_str]
                except KeyError:
                    severity = IssueSeverity.INFO
                db.add(ReviewFinding(
                    review_id=review_id,
                    category=category_enum,
                    severity=severity,
                    title=issue.get("title", ""),
                    description=issue.get("description", ""),
                    line_number=issue.get("line_number"),
                    fix_suggestion=issue.get("fix_suggestion", "")
                ))

        review = await db.get(Review, review_id)
        review.status = ReviewStatus.COMPLETED
        review.overall_score = results["overall_score"]
        review.bug_score = (results.get("bug") or {}).get("score")
        review.security_score = (results.get("security") or {}).get("score")
        review.performance_score = (results.get("performance") or {}).get("score")
        review.bestpractice_score = (results.get("best_practice") or {}).get("score")
        review.completed_at = datetime.now(timezone.utc)
        await db.commit()

        return {
            "review_id": str(review_id),
            "status": "completed",
            "overall_score": results["overall_score"],
            "language": language,
            "scores": {
                "bug": (results.get("bug") or {}).get("score"),
                "security": (results.get("security") or {}).get("score"),
                "performance": (results.get("performance") or {}).get("score"),
                "best_practice": (results.get("best_practice") or {}).get("score"),
            },
            "findings": {
                "bug": (results.get("bug") or {}).get("issues", []),
                "security": (results.get("security") or {}).get("issues", []),
                "performance": (results.get("performance") or {}).get("issues", []),
                "best_practice": (results.get("best_practice") or {}).get("issues", []),
            },
            "summaries": {
                "bug": (results.get("bug") or {}).get("summary", ""),
                "security": (results.get("security") or {}).get("summary", ""),
                "performance": (results.get("performance") or {}).get("summary", ""),
                "best_practice": (results.get("best_practice") or {}).get("summary", ""),
            }
        }

    except Exception as e:
        review = await db.get(Review, review_id)
        if review:
            review.status = ReviewStatus.FAILED
            review.error_message = str(e)
            await db.commit()
        raise HTTPException(status_code=500, detail=f"Review failed: {str(e)}")


# ── Full repo review — returns job_id immediately, Celery does the work ──
@router.post("/repo")
async def review_repo(
    body: RepoReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.github_access_token:
        raise HTTPException(
            status_code=403,
            detail="GitHub account not connected. Please login with GitHub first."
        )

    try:
        owner, repo_name = GitHubService.parse_repo_url(body.repo_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Create review record
    review = Review(
        user_id=current_user.id,
        pr_url=body.repo_url,
        status=ReviewStatus.PENDING,
        language="multiple"
    )
    db.add(review)
    await db.flush()
    review_id = str(review.id)
    await db.commit()

    # Send task to Celery — returns instantly
    task = run_repo_review_task.delay(
        review_id=review_id,
        owner=owner,
        repo_name=repo_name,
        problem=body.problem or "",
        github_token=current_user.github_access_token,
        github_username=current_user.github_username or ""
    )

    return {
        "job_id": review_id,
        "celery_task_id": task.id,
        "status": "pending",
        "message": "Repo review started. Poll /review/status/{job_id} for updates."
    }


# ── Poll status ──
@router.get("/status/{job_id}")
async def get_review_status(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Frontend calls this every 10 seconds.
    We check both Postgres (for final state) and Celery (for progress steps).
    `job_id` is typed as UUID so FastAPI validates and returns 422 on bad input
    instead of an unhandled 500 ValueError.
    """
    review = await db.get(Review, job_id)
    if not review:
        raise HTTPException(status_code=404, detail="Job not found")

    if review.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    response = {
        "job_id": str(job_id),
        "status": review.status.value,
        "created_at": review.created_at,
        "completed_at": review.completed_at,
        "error_message": review.error_message,
    }

    # If completed, build result from DB columns (pr_url, scores, file_summaries)
    if review.status.value == "completed":
        rich = review.langsmith_run_ids or {}
        response["result"] = {
            "pr_url": review.pr_url or "",
            "files_reviewed": rich.get("files_reviewed", 0),
            "files_fixed": rich.get("files_fixed", 0),
            "architectural_analysis": rich.get("architectural_analysis", {}),
            "file_summaries": rich.get("file_summaries", {}),
            "file_reviews": rich.get("file_reviews", {}),
        }

    # If still running, get the current step from Celery
    elif review.status.value == "running":
        from celery.result import AsyncResult
        from core.celery_app import celery_app
        try:
            result = AsyncResult(str(job_id), app=celery_app)
            if result.info and isinstance(result.info, dict):
                response["current_step"] = result.info.get("step", "Processing...")
        except Exception:
            pass  # Best-effort progress reporting

    return response


# ── Feedback on a finding ──
@router.post("/feedback")
async def submit_feedback(
    body: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    finding = await db.get(ReviewFinding, uuid.UUID(body.finding_id))
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    if body.feedback not in ["helpful", "not_helpful"]:
        raise HTTPException(status_code=400, detail="Feedback must be 'helpful' or 'not_helpful'")

    finding.user_feedback = body.feedback
    await db.commit()

    if finding.langsmith_run_id:
        try:
            from langsmith import Client
            client = Client()
            client.create_feedback(
                run_id=finding.langsmith_run_id,
                key="user_feedback",
                score=1.0 if body.feedback == "helpful" else 0.0,
            )
        except Exception as e:
            print(f"[LangSmith] Feedback logging failed: {e}")

    return {"message": "Feedback recorded"}