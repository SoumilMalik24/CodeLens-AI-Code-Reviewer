import os
from typing import Optional
from crewai import LLM,Agent, Task, Crew, Process
from agents.tools import detect_language, fetch_github_pr, _detect_language_impl
from core.config import settings

# Set LangSmith env vars — must happen before any LLM calls
os.environ["LANGSMITH_TRACING_V2"] = "true"
os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT

# The LLM all agents share
# GPT-4o gives the best code review quality
# temperature=0.1 keeps it focused — low creativity, high precision
llm = LLM(
    model="gpt-4o",
    api_key=settings.OPENAI_API_KEY,
    temperature=0.1
)

# ── AGENTS ──
# Each agent has a role (job title), goal (what they're trying to achieve),
# and backstory (context that shapes how the LLM plays the role).
# The backstory is surprisingly powerful — it makes the LLM think more like
# that specific expert rather than a generic assistant.

bug_agent = Agent(
    role="Senior Software Engineer specializing in bug detection",
    goal="Find all bugs, logic errors, null pointer risks, unhandled exceptions, and race conditions in the code",
    backstory="""You are a senior engineer with 10 years of experience debugging 
    production systems. You have seen every type of bug — off-by-one errors, 
    null pointer exceptions, race conditions, memory leaks. You are methodical 
    and never miss edge cases. You think about what happens when inputs are null, 
    empty, negative, or at boundary values.""",
    tools=[detect_language],
    llm=llm,
    verbose=True,  # shows agent's reasoning in terminal — great for learning
    allow_delegation=False  # this agent works alone, doesn't assign to others
)

security_agent = Agent(
    role="Application Security Engineer",
    goal="Identify all security vulnerabilities including OWASP Top 10, hardcoded secrets, injection attacks, and insecure configurations",
    backstory="""You are a security engineer who has conducted hundreds of security 
    audits and penetration tests. You think like an attacker — always looking for 
    ways to exploit the code. You know the OWASP Top 10 by heart and can spot 
    SQL injection, XSS, CSRF, insecure deserialization, and hardcoded credentials 
    instantly. You always reference the CVE or OWASP category for each finding.""",
    tools=[detect_language],
    llm=llm,
    verbose=True,
    allow_delegation=False
)

performance_agent = Agent(
    role="Performance Engineer and Systems Architect",
    goal="Find all performance bottlenecks including N+1 queries, unnecessary loops, blocking I/O, memory leaks, and inefficient algorithms",
    backstory="""You are a performance engineer who has optimized systems handling 
    millions of requests per second. You think in Big-O notation and always consider 
    memory usage alongside time complexity. You can spot an N+1 query problem 
    instantly and know exactly how to fix it with eager loading. You understand 
    database query optimization, caching strategies, and async patterns.""",
    tools=[detect_language],
    llm=llm,
    verbose=True,
    allow_delegation=False
)

bestpractice_agent = Agent(
    role="Staff Engineer and Code Quality Expert",
    goal="Evaluate code against best practices including SOLID principles, clean code, test coverage, documentation, and language-specific conventions",
    backstory="""You are a staff engineer who conducts code reviews daily and has 
    strong opinions about code quality. You care deeply about naming conventions, 
    single responsibility principle, DRY code, and proper error handling. You know 
    the style guides for Python (PEP8), JavaScript (Airbnb), Java (Google), and Go 
    by heart. You also flag missing tests and documentation.""",
    tools=[detect_language],
    llm=llm,
    verbose=True,
    allow_delegation=False
)

fix_engineer_agent = Agent(
    role="Senior Fix Engineer",
    goal="Rewrite code files to fix all identified issues while preserving the original logic and functionality",
    backstory="""You are a senior engineer who specializes in refactoring and fixing code.
    Given a file and a list of issues found by reviewers, you rewrite the entire file
    with all issues fixed. You never change functionality — only fix bugs, security issues,
    performance problems, and style violations. You add a comment above each fix explaining
    what you changed and why.""",
    tools=[detect_language],
    llm=llm,
    verbose=True,
    allow_delegation=False
)

architect_agent = Agent(
    role="Software Architect",
    goal="Analyze the overall codebase structure and identify cross-file architectural issues",
    backstory="""You are a software architect with 15 years of experience designing
    large-scale systems. You look at the big picture — how files interact with each other,
    whether the architecture follows good patterns, and whether there are systemic issues
    that span multiple files. You identify circular dependencies, inconsistent patterns,
    missing abstractions, and architectural anti-patterns.""",
    tools=[],
    llm=llm,
    verbose=True,
    allow_delegation=False
)

# ── TASK FACTORY ──
# We create tasks dynamically because the code changes per request.
# Each task specifies what to do, what to return, and which agent does it.

def create_review_tasks(code: str, language: str = "unknown"):
    
    code_context = f"Language: {language}\n\nCode to review:\n```\n{code}\n```"

    bug_task = Task(
        description=f"""Review the following code for bugs and errors.
        
{code_context}

Look for:
- Logic errors and incorrect conditions
- Null/undefined reference errors  
- Unhandled exceptions and missing error handling
- Off-by-one errors in loops and arrays
- Race conditions in concurrent code
- Incorrect type assumptions
- Infinite loops or recursion without base cases

For each issue found, identify the exact line number if possible.""",
        expected_output="""A JSON object with this exact structure:
{
    "score": 85,
    "issues": [
        {
            "severity": "critical|warning|info",
            "title": "Short title of the issue",
            "description": "Detailed explanation of the bug",
            "line_number": 42,
            "fix_suggestion": "The corrected code or approach"
        }
    ],
    "summary": "One paragraph summary of bug analysis"
}
Score should be 0-100 where 100 means no bugs found.""",
        agent=bug_agent
    )

    security_task = Task(
        description=f"""Review the following code for security vulnerabilities.

{code_context}

Look for:
- SQL injection vulnerabilities
- Cross-site scripting (XSS)
- Hardcoded secrets, API keys, or passwords
- Insecure direct object references
- Missing authentication or authorization checks
- Insecure cryptography or hashing
- Command injection
- Path traversal vulnerabilities
- OWASP Top 10 violations

Reference the specific OWASP category or CVE where applicable.""",
        expected_output="""A JSON object with this exact structure:
{
    "score": 90,
    "issues": [
        {
            "severity": "critical|warning|info",
            "title": "Short title of the vulnerability",
            "description": "Detailed explanation including OWASP category",
            "line_number": 15,
            "fix_suggestion": "The secure implementation"
        }
    ],
    "summary": "One paragraph summary of security analysis"
}
Score should be 0-100 where 100 means no vulnerabilities found.""",
        agent=security_agent
    )

    performance_task = Task(
        description=f"""Review the following code for performance issues.

{code_context}

Look for:
- N+1 database query problems
- Unnecessary loops or nested loops (O(n²) when O(n) is possible)
- Blocking synchronous I/O in async contexts
- Memory leaks or large object retention
- Missing pagination on large datasets
- Repeated expensive computations that could be cached
- Inefficient string concatenation
- Missing database indexes implied by query patterns

Include Big-O complexity analysis where relevant.""",
        expected_output="""A JSON object with this exact structure:
{
    "score": 75,
    "issues": [
        {
            "severity": "critical|warning|info",
            "title": "Short title of the performance issue",
            "description": "Detailed explanation with complexity analysis",
            "line_number": 28,
            "fix_suggestion": "The optimized implementation"
        }
    ],
    "summary": "One paragraph summary of performance analysis"
}
Score should be 0-100 where 100 means excellent performance.""",
        agent=performance_agent
    )

    bestpractice_task = Task(
        description=f"""Review the following code for best practices and code quality.

{code_context}

Look for:
- Naming convention violations (variables, functions, classes)
- Single Responsibility Principle violations
- Code duplication (DRY violations)
- Magic numbers or hardcoded values that should be constants
- Missing or inadequate comments and documentation
- Functions that are too long or doing too many things
- Missing input validation
- Inconsistent error handling patterns
- Missing or insufficient test coverage indicators
- Language-specific style guide violations""",
        expected_output="""A JSON object with this exact structure:
{
    "score": 80,
    "issues": [
        {
            "severity": "critical|warning|info",
            "title": "Short title of the issue",
            "description": "Detailed explanation with the best practice reference",
            "line_number": 5,
            "fix_suggestion": "The improved implementation"
        }
    ],
    "summary": "One paragraph summary of code quality analysis"
}
Score should be 0-100 where 100 means perfect best practices.""",
        agent=bestpractice_agent
    )

    return [bug_task, security_task, performance_task, bestpractice_task]





# ── CREW RUNNER ──
# This is what FastAPI calls when a review is submitted.
# It creates the crew, runs all 4 tasks, and returns the results.

async def run_code_review(code: str, language: str = "unknown") -> dict:
    """
    Runs all 4 review agents and returns their combined results.
    
    CrewAI with Process.sequential runs tasks one after another.
    Each task's output is available to subsequent tasks.
    
    We use sequential here because:
    1. CrewAI's parallel support is still maturing
    2. Sequential gives better LangSmith traces — you see the full chain
    3. GPT-4o is fast enough that 4 sequential calls take ~30-40 seconds total
    """
    tasks = create_review_tasks(code, language)

    crew = Crew(
        agents=[bug_agent, security_agent, performance_agent, bestpractice_agent],
        tasks=tasks,
        process=Process.sequential,
        verbose=True
    )

    # kickoff() runs the crew synchronously
    # We wrap it to handle the result parsing
    import asyncio
    result = await asyncio.get_event_loop().run_in_executor(
        None,  # uses default thread pool
        crew.kickoff  # the function to run
    )

    # Parse each task's output
    # CrewAI stores individual task outputs in result.tasks_output
    import json

    def parse_agent_output(raw_output: str) -> dict:
        """
        Extracts JSON from agent output.
        Agents sometimes wrap JSON in markdown code blocks — we strip those.
        """
        try:
            # Remove markdown code blocks if present
            cleaned = raw_output.strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                # Remove first line (```json) and last line (```)
                cleaned = "\n".join(lines[1:-1])
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # If parsing fails return a safe default
            return {
                "score": 0,
                "issues": [],
                "summary": raw_output[:500]
            }

    outputs = result.tasks_output
    bug_result = parse_agent_output(str(outputs[0]))
    security_result = parse_agent_output(str(outputs[1]))
    performance_result = parse_agent_output(str(outputs[2]))
    bestpractice_result = parse_agent_output(str(outputs[3]))

    # Overall score is the average of all 4 agents
    overall_score = (
        bug_result.get("score", 0) +
        security_result.get("score", 0) +
        performance_result.get("score", 0) +
        bestpractice_result.get("score", 0)
    ) / 4

    return {
        "overall_score": round(overall_score, 1),
        "bug": bug_result,
        "security": security_result,
        "performance": performance_result,
        "best_practice": bestpractice_result,
        "language": language
    }


async def run_repo_review(
    files_content: dict,  # {file_path: file_content}
    problem: Optional[str] = None
) -> dict:
    """
    Reviews multiple files and generates fixes for each.
    files_content = { "src/auth.py": "..code..", "src/models.py": "..code.." }
    problem = optional description of what the user is experiencing
    Returns per-file reviews and fixed code ready to push to GitHub.
    """
    results = {}
    fixed_files = {}

    problem_context = f"\n\nUser reported problem: {problem}" if problem else ""

    for file_path, content in files_content.items():
        if not content.strip():
            continue

        print(f"[Crew] Reviewing {file_path}...")
        language = _detect_language_impl(content)

        # Truncate very large files — keep first 300 lines
        lines = content.split('\n')
        if len(lines) > 300:
            content_for_review = '\n'.join(lines[:300])
            truncated = True
        else:
            content_for_review = content
            truncated = False

        # Review tasks for this file
        file_context = f"File: {file_path}\nLanguage: {language}{problem_context}\n\n```\n{content_for_review}\n```"

        review_task = Task(
            description=f"""Review this file for ALL categories of issues — bugs, security, 
            performance, and best practices.
            
            {file_context}
            
            Be thorough but focus on real issues, not nitpicks.
            If a problem description was provided, pay extra attention to code related to that problem.""",
            expected_output="""JSON object:
{
    "bug_score": 85,
    "security_score": 90,
    "performance_score": 75,
    "bestpractice_score": 80,
    "issues": [
        {
            "category": "bug|security|performance|best_practice",
            "severity": "critical|warning|info",
            "title": "Issue title",
            "description": "What is wrong and why",
            "line_number": 42,
            "fix_suggestion": "The corrected code"
        }
    ],
    "summary": "Overall assessment of this file"
}""",
            agent=bug_agent  # bug agent leads but covers all categories for speed
        )

        fix_task = Task(
            description=f"""You will receive the review findings for this file.
            Rewrite the ENTIRE file with ALL issues fixed.
            
            Original file ({file_path}):
            ```
            {content_for_review}
            ```
            Rules:
            - Fix every issue identified in the review
            - Do NOT change any functionality
            - Add a comment above each fix: # FIX: what was changed and why
            - Return the complete rewritten file, not just the changed parts""",
            expected_output="The complete rewritten file content as a plain string. No markdown, no code blocks, just the raw code.",
            agent=fix_engineer_agent,
            context=[review_task]  # fix agent reads the review task output
        )

        crew = Crew(
            agents=[bug_agent, fix_engineer_agent],
            tasks=[review_task, fix_task],
            process=Process.sequential,
            verbose=True
        )

        import asyncio
        result = await asyncio.get_event_loop().run_in_executor(None, crew.kickoff)
        outputs = result.tasks_output

        import json
        def safe_parse(raw):
            try:
                cleaned = str(raw).strip()
                if cleaned.startswith("```"):
                    lines = cleaned.split("\n")
                    cleaned = "\n".join(lines[1:-1])
                return json.loads(cleaned)
            except:
                return {"bug_score": 0, "security_score": 0, "performance_score": 0, "bestpractice_score": 0, "issues": [], "summary": str(raw)[:300]}

        review_result = safe_parse(str(outputs[0]))
        fixed_code = str(outputs[1]).strip()

        # Remove any accidental markdown wrapping from fix output
        if fixed_code.startswith("```"):
            lines_list = fixed_code.split("\n")
            fixed_code = "\n".join(lines_list[1:-1])

        results[file_path] = review_result
        fixed_files[file_path] = fixed_code

    # Architect agent does cross-file analysis
    all_summaries = "\n\n".join([
        f"File: {path}\nSummary: {res.get('summary', '')}\nIssues: {len(res.get('issues', []))}"
        for path, res in results.items()
    ])

    arch_task = Task(
        description=f"""Analyze this codebase at an architectural level.
        
        Files reviewed:
        {all_summaries}
        
        {'User reported problem: ' + problem if problem else ''}
        
        Identify cross-file issues, architectural patterns, and systemic problems.""",
        expected_output="""JSON:
{
    "architectural_issues": ["issue 1", "issue 2"],
    "patterns_detected": ["pattern 1"],
    "overall_assessment": "paragraph summary",
    "priority_fixes": ["most important fix first", "second most important"]
}""",
        agent=architect_agent
    )

    arch_crew = Crew(agents=[architect_agent], tasks=[arch_task], process=Process.sequential, verbose=True)
    arch_result = await asyncio.get_event_loop().run_in_executor(None, arch_crew.kickoff)

    def safe_parse_arch(raw):
        try:
            cleaned = str(raw).strip()
            if cleaned.startswith("```"):
                lines = cleaned.split("\n")
                cleaned = "\n".join(lines[1:-1])
            return json.loads(cleaned)
        except:
            return {"architectural_issues": [], "patterns_detected": [], "overall_assessment": str(raw)[:500], "priority_fixes": []}

    arch_analysis = safe_parse_arch(str(arch_result.tasks_output[0]))

    return {
        "file_reviews": results,
        "fixed_files": fixed_files,
        "architectural_analysis": arch_analysis
    }