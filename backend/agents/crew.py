import os
from typing import Optional
from crewai import LLM, Agent, Task, Crew, Process
from agents.tools import detect_language, fetch_github_pr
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
        """
        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            return {"error": "Failed to parse JSON"}

    # FIX: Added error handling for JSON parsing to prevent unhandled exceptions
    parsed_results = [parse_agent_output(output) for output in result.tasks_output]

    # FIX: Added a return statement to ensure the function returns the parsed results
    return parsed_results