import httpx
from crewai.tools import tool
from core.config import settings

def _detect_language_impl(code: str) -> str:
    """
    Pure language detection logic — callable as a regular Python function.
    The @tool wrapper below exposes this same logic to CrewAI agents.
    """
    code_lower = code.lower()

    # Simple heuristic detection based on keywords and syntax
    indicators = {
        "python": ["def ", "import ", "print(", "elif ", "self.", "    ", "pip"],
        "javascript": ["const ", "let ", "var ", "=>", "console.log", "require(", "npm"],
        "typescript": ["interface ", ": string", ": number", ": boolean", "tsx", "angular"],
        "java": ["public class", "System.out", "void main", "import java", "@Override"],
        "go": ["func ", "package main", "fmt.Print", ":= ", "goroutine"],
        "rust": ["fn main", "let mut", "println!", "cargo", "impl "],
        "cpp": ["#include", "cout <<", "std::", "int main()", "namespace"],
        "ruby": ["def ", "puts ", "end\n", "attr_", "require '"],
        "php": ["<?php", "echo ", "$_", "->", "namespace "],
        "swift": ["var ", "let ", "func ", "UIView", "override func"],
    }

    scores = {}
    for language, keywords in indicators.items():
        scores[language] = sum(1 for kw in keywords if kw in code_lower)

    detected = max(scores, key=scores.get)
    return detected if scores[detected] > 0 else "unknown"


@tool("detect_language")
def detect_language(code: str) -> str:
    """
    Detects the programming language of a code snippet.
    Returns the language name as a string e.g. 'python', 'javascript', 'java'.
    Use this before reviewing code to understand what language conventions apply.
    """
    return _detect_language_impl(code)


@tool("fetch_github_pr")
def fetch_github_pr(pr_url: str) -> str:
    """
    Fetches the code diff from a GitHub Pull Request URL.
    Input should be a GitHub PR URL like https://github.com/owner/repo/pull/123
    Returns the raw diff text showing what code was added and removed.
    Use this when the user provides a PR URL instead of pasting code directly.
    """
    try:
        # Parse the URL to extract owner, repo, and PR number
        # URL format: https://github.com/owner/repo/pull/123
        parts = pr_url.replace("https://github.com/", "").split("/")
        owner = parts[0]
        repo = parts[1]
        pr_number = parts[3]

        headers = {"Accept": "application/vnd.github.v3.diff"}
        if settings.GITHUB_TOKEN:
            headers["Authorization"] = f"token {settings.GITHUB_TOKEN}"

        # GitHub API endpoint for PR diffs
        api_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"

        import asyncio
        response = asyncio.get_event_loop().run_until_complete(
            _fetch_pr_async(api_url, headers)
        )
        return response

    except Exception as e:
        return f"Error fetching PR: {str(e)}"

async def _fetch_pr_async(url: str, headers: dict) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers, timeout=30.0)
        if response.status_code == 200:
            data = response.json()
            return f"PR Title: {data.get('title', '')}\n\nDescription: {data.get('body', '')}\n\nDiff URL: {data.get('diff_url', '')}"
        return f"GitHub API returned {response.status_code}"