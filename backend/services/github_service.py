import httpx
import base64
from typing import Optional

class GitHubService:
    """
    Handles all GitHub API operations using the user's OAuth token.
    Every method takes the token as a parameter so we never store it
    in the class itself — keeping it stateless and thread-safe.
    """

    BASE_URL = "https://api.github.com"

    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }

    async def get_repo_info(self, owner: str, repo: str) -> dict:
        """Fetches basic repo info — default branch, description etc."""
        async with httpx.AsyncClient() as client:
            res = await client.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}",
                headers=self.headers
            )
            res.raise_for_status()
            return res.json()

    async def get_file_tree(self, owner: str, repo: str, branch: str = "main") -> list:
        """
        Fetches the complete file tree of a repo recursively.
        Returns a flat list of all file paths.
        We use this to find which files to review.
        """
        async with httpx.AsyncClient() as client:
            res = await client.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1",
                headers=self.headers
            )
            if res.status_code != 200:
                # Try 'master' if 'main' doesn't exist
                res = await client.get(
                    f"{self.BASE_URL}/repos/{owner}/{repo}/git/trees/master?recursive=1",
                    headers=self.headers
                )
            data = res.json()
            return [
                item for item in data.get("tree", [])
                if item["type"] == "blob"  # only files, not directories
            ]

    async def get_file_content(self, owner: str, repo: str, path: str) -> str:
        """
        Fetches the content of a single file.
        GitHub returns file content as base64 encoded — we decode it.
        """
        async with httpx.AsyncClient() as client:
            res = await client.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}",
                headers=self.headers
            )
            if res.status_code != 200:
                return ""
            data = res.json()
            content_b64 = data.get("content", "")
            # Remove newlines GitHub adds to the base64 string
            content_b64 = content_b64.replace("\n", "")
            return base64.b64decode(content_b64).decode("utf-8", errors="ignore")

    async def get_file_sha(self, owner: str, repo: str, path: str) -> Optional[str]:
        """
        Gets the SHA of a file — needed when updating an existing file.
        GitHub requires the current SHA to prevent overwriting concurrent changes.
        """
        async with httpx.AsyncClient() as client:
            res = await client.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}",
                headers=self.headers
            )
            if res.status_code != 200:
                return None
            return res.json().get("sha")

    async def fork_repo(self, owner: str, repo: str) -> dict:
        """
        Forks the repo into the authenticated user's account.
        Returns the fork info including the new owner and repo name.
        Forking is async on GitHub — we wait for it to be ready.
        """
        async with httpx.AsyncClient() as client:
            res = await client.post(
                f"{self.BASE_URL}/repos/{owner}/{repo}/forks",
                headers=self.headers
            )
            res.raise_for_status()
            fork = res.json()

            # Wait for fork to be ready — GitHub forks asynchronously
            import asyncio
            for _ in range(10):
                await asyncio.sleep(3)
                check = await client.get(
                    f"{self.BASE_URL}/repos/{fork['owner']['login']}/{fork['name']}",
                    headers=self.headers
                )
                if check.status_code == 200:
                    break

            return fork

    async def create_branch(self, owner: str, repo: str, branch_name: str, from_branch: str = "main") -> bool:
        """
        Creates a new branch in the repo.
        We create 'ai-review/fixes' to push our changes to.
        """
        async with httpx.AsyncClient() as client:
            # Get the SHA of the latest commit on the base branch
            ref_res = await client.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/git/ref/heads/{from_branch}",
                headers=self.headers
            )
            if ref_res.status_code != 200:
                # Try master if main doesn't exist
                ref_res = await client.get(
                    f"{self.BASE_URL}/repos/{owner}/{repo}/git/ref/heads/master",
                    headers=self.headers
                )

            sha = ref_res.json()["object"]["sha"]

            # Create the new branch pointing to that commit
            res = await client.post(
                f"{self.BASE_URL}/repos/{owner}/{repo}/git/refs",
                headers=self.headers,
                json={
                    "ref": f"refs/heads/{branch_name}",
                    "sha": sha
                }
            )
            return res.status_code in [200, 201]

    async def push_file(
        self,
        owner: str,
        repo: str,
        path: str,
        content: str,
        branch: str,
        message: str
    ) -> bool:
        """
        Pushes a single file to a specific branch.
        If the file already exists, updates it (requires current SHA).
        If it's new, creates it.
        Content is base64 encoded before sending — GitHub requires this.
        """
        content_b64 = base64.b64encode(content.encode("utf-8")).decode("utf-8")
        sha = await self.get_file_sha(owner, repo, path)

        payload = {
            "message": message,
            "content": content_b64,
            "branch": branch
        }
        if sha:
            payload["sha"] = sha  # required when updating existing file

        async with httpx.AsyncClient() as client:
            res = await client.put(
                f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}",
                headers=self.headers,
                json=payload
            )
            return res.status_code in [200, 201]

    async def create_pull_request(
        self,
        original_owner: str,
        original_repo: str,
        fork_owner: str,
        branch_name: str,
        title: str,
        body: str,
        base_branch: str = "main"
    ) -> dict:
        """
        Creates a PR from fork:branch → original:main.
        The head format is 'fork_owner:branch_name' which tells GitHub
        to pull from that specific fork and branch.
        """
        async with httpx.AsyncClient() as client:
            res = await client.post(
                f"{self.BASE_URL}/repos/{original_owner}/{original_repo}/pulls",
                headers=self.headers,
                json={
                    "title": title,
                    "body": body,
                    "head": f"{fork_owner}:{branch_name}",
                    "base": base_branch,
                    "maintainer_can_modify": True
                }
            )
            if res.status_code not in [200, 201]:
                raise Exception(f"PR creation failed: {res.text}")
            return res.json()

    @staticmethod
    def parse_repo_url(url: str) -> tuple[str, str]:
        """
        Parses a GitHub URL into (owner, repo).
        Handles formats:
        - https://github.com/owner/repo
        - https://github.com/owner/repo.git
        - github.com/owner/repo
        """
        url = url.replace("https://", "").replace("http://", "").replace(".git", "")
        parts = url.split("/")
        github_index = next((i for i, p in enumerate(parts) if "github.com" in p), -1)
        if github_index == -1:
            raise ValueError("Not a valid GitHub URL")
        owner = parts[github_index + 1]
        repo = parts[github_index + 2]
        return owner, repo

    @staticmethod
    def select_important_files(files: list, problem: Optional[str] = None) -> list:
        """
        Selects the most important files to review from the full file tree.
        Filters out non-code files and ranks by importance.
        Caps at 20 files to control cost.
        """
        # Extensions we care about
        code_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go',
            '.rs', '.rb', '.php', '.swift', '.kt', '.cs', '.cpp', '.c'
        }

        # Paths to always skip
        skip_patterns = [
            'node_modules', '.git', '__pycache__', '.venv', 'venv',
            'dist', 'build', '.next', 'coverage', 'vendor',
            'package-lock.json', 'yarn.lock', 'poetry.lock',
            'migrations', 'alembic/versions'
        ]

        # Filter to only code files
        code_files = [
            f for f in files
            if any(f["path"].endswith(ext) for ext in code_extensions)
            and not any(skip in f["path"] for skip in skip_patterns)
        ]

        # Score each file by importance
        def importance_score(file_path: str) -> int:
            score = 0
            path = file_path.lower()

            # Entry points are most important
            if any(name in path for name in ['main', 'app', 'index', 'server']):
                score += 10
            # Core logic files
            if any(name in path for name in ['route', 'controller', 'handler', 'view']):
                score += 8
            if any(name in path for name in ['model', 'schema', 'entity']):
                score += 7
            if any(name in path for name in ['service', 'manager', 'helper']):
                score += 6
            if any(name in path for name in ['auth', 'security', 'middleware']):
                score += 9
            if any(name in path for name in ['config', 'setting']):
                score += 5
            # If problem provided, boost files that mention problem keywords
            if problem:
                problem_words = problem.lower().split()
                if any(word in path for word in problem_words):
                    score += 15
            return score

        ranked = sorted(code_files, key=lambda f: importance_score(f["path"]), reverse=True)
        return ranked[:20]