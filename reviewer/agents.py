import json
from .models import FileDiff, Issue, Severity, Category
from .llm import LLMClient


SECURITY_SYSTEM = """You are a senior security engineer reviewing code changes.
Analyze the diff for security vulnerabilities. Focus on:
- SQL injection, command injection, XSS
- Authentication/authorization bypass
- Secrets, API keys, tokens exposed in code
- Insecure cryptography, weak hashing
- Path traversal, SSRF, open redirect
- Unsafe deserialization
- Race conditions in security-critical paths

Respond with ONLY valid JSON:
{
  "issues": [
    {
      "file": "path/to/file.py",
      "line": 42,
      "severity": "critical|warning|suggestion",
      "title": "Short title",
      "description": "Detailed explanation",
      "suggestion": "How to fix",
      "code_snippet": "the vulnerable code",
      "fix_code": "the fixed code"
    }
  ]
}
If no issues found, return {"issues": []}. Be thorough but avoid false positives."""


PERF_SYSTEM = """You are a performance engineer reviewing code changes.
Analyze the diff for performance issues:
- N+1 database queries
- Unbounded loops or recursion
- Memory leaks (unclosed resources, growing caches)
- Blocking I/O in async contexts
- O(n²) or worse algorithmic complexity
- Missing indexes for queried fields
- Large payload serialization in hot paths

Respond with ONLY valid JSON matching the same schema as security review.
If no issues found, return {"issues": []}."""


QUALITY_SYSTEM = """You are a senior software engineer reviewing code quality.
Analyze the diff for:
- Poor naming (variables, functions, classes)
- Missing error handling or bare except clauses
- Code duplication
- Violations of SOLID principles
- Missing type hints / type annotations
- Dead code or unreachable branches
- Missing docstrings for public APIs
- Inconsistent patterns with surrounding code

Respond with ONLY valid JSON matching the same schema.
Highlight positive patterns too (severity: "positive").
If no issues found, return {"issues": []}."""


class ReviewAgents:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def security_scan(self, files: list[FileDiff]) -> list[Issue]:
        return await self._analyze(files, SECURITY_SYSTEM, Category.SECURITY)

    async def performance_scan(self, files: list[FileDiff]) -> list[Issue]:
        return await self._analyze(files, PERF_SYSTEM, Category.PERFORMANCE)

    async def quality_scan(self, files: list[FileDiff]) -> list[Issue]:
        return await self._analyze(files, QUALITY_SYSTEM, Category.QUALITY)

    async def _analyze(self, files: list[FileDiff], system: str, default_cat: Category) -> list[Issue]:
        diff_text = self._format_diff(files)
        if not diff_text.strip():
            return []

        prompt = f"Review these code changes:\n\n{diff_text}"
        try:
            response, tokens = await self.llm.analyze(prompt, system)
            response = response.strip()
            if response.startswith("```"):
                response = response.split("\n", 1)[1].rsplit("```", 1)[0]

            data = json.loads(response)
            issues = []
            for item in data.get("issues", []):
                issues.append(Issue(
                    file=item.get("file", "unknown"),
                    line=item.get("line"),
                    severity=Severity(item.get("severity", "warning")),
                    category=default_cat,
                    title=item.get("title", "Issue"),
                    description=item.get("description", ""),
                    suggestion=item.get("suggestion"),
                    code_snippet=item.get("code_snippet"),
                    fix_code=item.get("fix_code"),
                ))
            return issues
        except Exception:
            return []

    def _format_diff(self, files: list[FileDiff]) -> str:
        parts = []
        for f in files:
            parts.append(f"--- {f.file_path} ({f.language}) ---")
            for line in f.additions[:100]:
                parts.append(f"+ {line}")
            parts.append("")
        return "\n".join(parts)
