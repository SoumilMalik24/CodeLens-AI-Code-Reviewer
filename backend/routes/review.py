import uuid
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from models.review import Review, ReviewFinding, ReviewStatus, IssueCategory, IssueSeverity
from agents.crew import run_code_review
from agents.tools import detect_language
from services.github_service import GitHubService
from agents.crew import run_repo_review
from validators import url as url_validator  # FIX: Added URL validation

router = APIRouter(prefix="/review", tags=["review"])

class CodeReviewRequest(BaseModel):
    code: str
    language: Optional[str] = None  # if None we auto-detect

class PRReviewRequest(BaseModel):
    pr_url: str

class FeedbackRequest(BaseModel):
    finding_id: str
    feedback: str  # "helpful" or "not_helpful"

class RepoReviewRequest(BaseModel):
    repo_url: str
    problem: Optional[str] = None

@router.post("/code")
async def review_code(
    body: CodeReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Main endpoint. Takes code, runs all 4 CrewAI agents, saves results.
    This takes 30-60 seconds — the agents are actually thinking.
    """
    # FIX: Check if code is None
    if not body.code:
        raise HTTPException(status_code=400, detail="Code cannot be empty")

    # Auto-detect language if not provided
    try:
        language = body.language or detect_language(body.code)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Language detection failed: {str(e)}")

    # Create a pending review record immediately
    # This way we have an ID to return even before agents finish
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
        # Run the CrewAI crew — this is where the magic happens
        # All 4 agents review the code and return structured results
        results = await run_code_review(body.code, language)

        # Save findings to database
        all_findings = []
        category_map = {
            "bug": IssueCategory.BUG,
            "security": IssueCategory.SECURITY,
            "performance": IssueCategory.PERFORMANCE,
            "best_practice": IssueCategory.BEST_PRACTICE
        }

        for category_key, category_enum in category_map.items():
            agent_result = results.get(category_key, {})
            for issue in agent_result.get("issues", []):
                severity_str = issue.get("severity", "info").upper()
                try:
                    severity = IssueSeverity[severity_str]
                except KeyError:
                    severity = IssueSeverity.INFO

                finding = ReviewFinding(
                    review_id=review_id,
                    category=category_enum,
                    severity=severity,
                    title=issue.get("title", ""),
                    description=issue.get("description", ""),
                    line_number=issue.get("line_number"),
                    fix_suggestion=issue.get("fix_suggestion", "")
                )
                all_findings.append(finding)

        # Re-fetch the review in the new session
        review = await db.get(Review, review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        review.status = ReviewStatus.COMPLETED
        review.overall_score = results["overall_score"]
        review.bug_score = results["bug"].get("score")
        review.security_score = results["security"].get("score")
        review.performance_score = results["performance"].get("score")
        review.bestpractice_score = results["best_practice"].get("score")
        review.completed_at = datetime.now(timezone.utc)

        for finding in all_findings:
            db.add(finding)

        await db.commit()

        return {
            "review_id": str(review_id),
            "status": "completed",
            "overall_score": results["overall_score"],
            "language": language,
            "scores": {
                "bug": results["bug"].get("score"),
                "security": results["security"].get("score"),
                "performance": results["performance"].get("score"),
                "best_practice": results["best_practice"].get("score"),
            },
            "findings": {
                "bug": results["bug"].get("issues", []),
                "security": results["security"].get("issues", []),
                "performance": results["performance"].get("issues", []),
                "best_practice": results["best_practice"].get("issues", []),
            },
            "summaries": {
                "bug": results["bug"].get("summary", ""),
                "security": results["security"].get("summary", ""),
                "performance": results["performance"].get("summary", ""),
                "best_practice": results["best_practice"].get("summary", ""),
            }
        }

    except Exception as e:
        # Mark review as failed
        review = await db.get(Review, review_id)
        if review:
            review.status = ReviewStatus.FAILED
            review.error_message = str(e)
            await db.commit()
        raise HTTPException(status_code=500, detail=f"Review failed: {str(e)}")


@router.post("/pr")
async def review_pr(
    body: PRReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Reviews a GitHub PR by fetching its diff first."""
    # FIX: Validate PR URL
    if not url_validator(body.pr_url):
        raise HTTPException(status_code=400, detail="Invalid PR URL")

    from agents.tools import fetch_github_pr

    try:
        pr_content = fetch_github_pr(body.pr_url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch PR: {str(e)}")

    if pr_content.startswith("Error"):
        raise HTTPException(status_code=400, detail=pr_content)

    # Treat the PR diff as code and review it
    return await review_code(
        CodeReviewRequest(code=pr_content, language="diff"),
        db=db,
        current_user=current_user
    )


@router.post("/feedback")
async def submit_feedback(
    body: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    User gives thumbs up/down on a finding.
    We store this in the database and log it to LangSmith as human feedback.
    Over time this data tells us which agent findings are actually useful.
    """
    finding = await db.get(ReviewFinding, uuid.UUID(body.finding_id))
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    if body.feedback not in ["helpful", "not_helpful"]:
        raise HTTPException(status_code=400, detail="Feedback must be 'helpful' or 'not_helpful'")

    finding.user_feedback = body.feedback
    await db.commit()

    # Log to LangSmith if we have a run ID for this finding
    if finding.langsmith_run_id:
        try:
            from langsmith import Client
            client = Client()
            client.create_feedback(
                run_id=finding.langsmith_run_id,
                key="user_feedback",
                score=1.0 if body.feedback == "helpful" else 0.0,
                comment=body.feedback
            )
        except Exception as e:
            print(f"[LangSmith] Feedback logging failed: {e}")

    return {"message": "Feedback recorded", "finding_id": body.finding_id}


@router.post("/repo")
async def review_repo(
    body: RepoReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Full codebase review with automatic PR creation.
    
    Flow:
    1. Parse repo URL
    2. Fetch file tree, select important files
    3. Run CrewAI review + fix on each file
    4. Fork the repo
    5. Push fixed files to a new branch
    6. Create a PR
    7. Return PR URL to user
    """
    # FIX: Validate Repo URL
    if not url_validator(body.repo_url):
        raise HTTPException(status_code=400, detail="Invalid repository URL")

    if not current_user.github_access_token:
        raise HTTPException(
            status_code=403,
            detail="GitHub account not connected. Please login with GitHub first."
        )

    try:
        owner, repo_name = GitHubService.parse_repo_url(body.repo_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    github = GitHubService(current_user.github_access_token)

    # Create review record
    review = Review(
        user_id=current_user.id,
        pr_url=body.repo_url,
        status=ReviewStatus.RUNNING,
        language="multiple"
    )
    db.add(review)
    await db.flush()
    review_id = review.id
    await db.commit()

    try:
        # Step 1 — get repo info and file tree
        print(f"[Repo Review] Fetching file tree for {owner}/{repo_name}")
        repo_info = await github.get_repo_info(owner, repo_name)
        default_branch = repo_info.get("default_branch", "main")

        all_files = await github.get_file_tree(owner, repo_name, default_branch)
        important_files = GitHubService.select_important_files(all_files, body.problem)

        print(f"[Repo Review] Selected {len(important_files)} files to review")

        # Step 2 — fetch content of each selected file
        files_content = {}
        for file_info in important_files:
            content = await github.get_file_content(owner, repo_name, file_info["path"])
            if content:
                files_content[file_info["path"]] = content

        # Step 3 — run CrewAI review and get fixes
        print(f"[Repo Review] Running CrewAI on {len(files_content)} files")
        crew_results = await run_repo_review(files_content, body.problem)

        # Step 4 — fork the repo
        print(f"[Repo Review] Forking {owner}/{repo_name}")
        fork = await github.fork_repo(owner, repo_name)
        fork_owner = fork["owner"]["login"]
        fork_repo = fork["name"]

        # Step 5 — create a new branch on the fork
        branch_name = "ai-review/fixes"
        await github.create_branch(fork_owner, fork_repo, branch_name, default_branch)

        # Step 6 — push each fixed file to the branch
        files_fixed = 0
        for file_path, fixed_content in crew_results["fixed_files"].items():
            if fixed_content.strip():
                success = await github.push_file(
                    fork_owner, fork_repo,
                    file_path, fixed_content,
                    branch_name,
                    f"fix: AI code review fixes for {file_path}"
                )
                if success:
                    files_fixed += 1

        # Step 7 — build PR body from review results
        pr_body = _build_pr_body(crew_results, body.problem, files_content)

        # Step 8 — create the pull request
        print(f"[Repo Review] Creating PR")
        pr = await github.create_pull_request(
            fork_owner, fork_repo, branch_name, default_branch,
            title="AI Review Fixes",
            body=pr_body
        )

        # Update review with PR URL
        review = await db.get(Review, review_id)
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        review.status = ReviewStatus.COMPLETED
        review.pr_url = pr["html_url"]
        review.completed_at = datetime.now(timezone.utc)
        await db.commit()

        return {"pr_url": pr["html_url"]}

    except Exception as e:
        # Mark review as failed
        review = await db.get(Review, review_id)
        if review:
            review.status = ReviewStatus.FAILED
            review.error_message = str(e)
            await db.commit()
        raise HTTPException(status_code=500, detail=f"Repository review failed: {str(e)}")