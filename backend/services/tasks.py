import os
os.environ["LANGSMITH_TRACING_V2"] = "true"

import asyncio
import uuid
from datetime import datetime, timezone
from celery import shared_task
from core.celery_app import celery_app
from core.config import settings

os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT

@celery_app.task(bind=True, name="run_repo_review_task")
def run_repo_review_task(
    self,
    review_id: str,
    owner: str,
    repo_name: str,
    problem: str,
    github_token: str,
    github_username: str
):
    """
    Celery task for full repo review + PR creation.
    `bind=True` gives us `self` so we can update task state.
    We use asyncio.run() because our agents and GitHub service are async
    but Celery tasks are synchronous by default.
    """
    asyncio.run(_run_repo_review_async(
        self, review_id, owner, repo_name,
        problem, github_token, github_username
    ))


async def _run_repo_review_async(
    task,
    review_id: str,
    owner: str,
    repo_name: str,
    problem: str,
    github_token: str,
    github_username: str
):
    from core.database import AsyncSessionLocal
    from models.user import User
    from models.review import Review, ReviewStatus
    from services.github_service import GitHubService
    from agents.crew import run_repo_review

    async with AsyncSessionLocal() as db:
        try:
            # Update task state so frontend knows what's happening
            task.update_state(state="PROGRESS", meta={"step": "Fetching repository files..."})

            review = await db.get(Review, uuid.UUID(review_id))
            review.status = ReviewStatus.RUNNING
            await db.commit()

            github = GitHubService(github_token)

            # Step 1 — fetch file tree
            print(f"[Task] Fetching file tree for {owner}/{repo_name}")
            repo_info = await github.get_repo_info(owner, repo_name)
            default_branch = repo_info.get("default_branch", "main")
            all_files = await github.get_file_tree(owner, repo_name, default_branch)
            important_files = GitHubService.select_important_files(all_files, problem or None)

            # Step 2 — fetch file contents
            task.update_state(state="PROGRESS", meta={"step": f"Reading {len(important_files)} files..."})
            files_content = {}
            for file_info in important_files:
                content = await github.get_file_content(owner, repo_name, file_info["path"])
                if content:
                    files_content[file_info["path"]] = content

            # Step 3 — run CrewAI
            task.update_state(state="PROGRESS", meta={"step": f"Running AI agents on {len(files_content)} files..."})
            print(f"[Task] Running CrewAI on {len(files_content)} files")
            crew_results = await run_repo_review(files_content, problem or None)

            # Step 4 — fork repo
            task.update_state(state="PROGRESS", meta={"step": "Forking repository..."})
            fork = await github.fork_repo(owner, repo_name)
            fork_owner = fork["owner"]["login"]
            fork_repo = fork["name"]

            # Step 5 — create branch and push fixes
            branch_name = "ai-review/fixes"
            await github.create_branch(fork_owner, fork_repo, branch_name, default_branch)

            task.update_state(state="PROGRESS", meta={"step": "Pushing fixes to GitHub..."})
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

            # Step 6 — create PR
            task.update_state(state="PROGRESS", meta={"step": "Creating pull request..."})
            pr_body = _build_pr_body(crew_results, problem or None)
            pr = await github.create_pull_request(
                original_owner=owner,
                original_repo=repo_name,
                fork_owner=fork_owner,
                branch_name=branch_name,
                title="🤖 AI Code Review: Automated fixes",
                body=pr_body,
                base_branch=default_branch
            )

            pr_url = pr.get("html_url", "")

            # Compute aggregate scores across all files
            all_reviews = list(crew_results["file_reviews"].values())
            def avg(key):
                vals = [r.get(key) for r in all_reviews if r.get(key) is not None]
                return round(sum(vals) / len(vals), 1) if vals else None

            file_summaries = {
                path: {
                    "bug_score": res.get("bug_score"),
                    "security_score": res.get("security_score"),
                    "performance_score": res.get("performance_score"),
                    "bestpractice_score": res.get("bestpractice_score"),
                    "issues_found": len(res.get("issues", []))
                }
                for path, res in crew_results["file_reviews"].items()
            }

            # Save final result into DB — source of truth for the status endpoint
            review = await db.get(Review, uuid.UUID(review_id))
            review.status = ReviewStatus.COMPLETED
            review.completed_at = datetime.now(timezone.utc)
            review.pr_url = pr_url
            review.bug_score = avg("bug_score")
            review.security_score = avg("security_score")
            review.performance_score = avg("performance_score")
            review.bestpractice_score = avg("bestpractice_score")
            review.overall_score = avg("bug_score")  # simple proxy
            # Reuse langsmith_run_ids JSON column to store rich result payload
            review.langsmith_run_ids = {
                "files_reviewed": len(files_content),
                "files_fixed": files_fixed,
                "architectural_analysis": crew_results["architectural_analysis"],
                "file_summaries": file_summaries,
                "file_reviews": {
                    path: {
                        "summary": res.get("summary", ""),
                        "issues": res.get("issues", [])
                    }
                    for path, res in crew_results["file_reviews"].items()
                },
            }
            await db.commit()

            print(f"[Task] Completed. PR: {pr_url}")

            return {
                "review_id": review_id,
                "status": "completed",
                "pr_url": pr_url,
                "files_reviewed": len(files_content),
                "files_fixed": files_fixed,
                "architectural_analysis": crew_results["architectural_analysis"],
                "file_summaries": file_summaries,
            }

        except Exception as e:
            print(f"[Task] Failed: {e}")
            try:
                review = await db.get(Review, uuid.UUID(review_id))
                if review:
                    from models.review import ReviewStatus
                    review.status = ReviewStatus.FAILED
                    review.error_message = str(e)
                    await db.commit()
            except:
                pass
            raise


def _build_pr_body(crew_results: dict, problem=None) -> str:
    arch = crew_results.get("architectural_analysis", {})
    file_reviews = crew_results.get("file_reviews", {})
    total_issues = sum(len(r.get("issues", [])) for r in file_reviews.values())

    problem_section = f"### Problem reported\n> {problem}\n" if problem else ""
    
    body = f"""## 🤖 AI Code Review — Automated Fixes

{problem_section}

### Summary
- **Files reviewed:** {len(file_reviews)}
- **Total issues found:** {total_issues}
- **Files with fixes applied:** {len(crew_results.get('fixed_files', {}))}

### Architectural assessment
{arch.get('overall_assessment', 'N/A')}

"""
    if arch.get("architectural_issues"):
        body += "### Cross-file issues\n"
        for issue in arch["architectural_issues"]:
            body += f"- {issue}\n"
        body += "\n"

    if arch.get("priority_fixes"):
        body += "### Priority fixes\n"
        for i, fix in enumerate(arch["priority_fixes"], 1):
            body += f"{i}. {fix}\n"
        body += "\n"

    body += "### Per-file breakdown\n\n"
    for file_path, review in file_reviews.items():
        issues = review.get("issues", [])
        critical = [i for i in issues if i.get("severity") == "critical"]
        body += f"**`{file_path}`** — {len(issues)} issues"
        if critical:
            body += f" ({len(critical)} critical)"
        body += f"\n> {review.get('summary', '')[:200]}\n\n"

    body += "---\n*Generated by AI Code Reviewer*"
    return body