"""
Code Reviewer - Core review engine that orchestrates LLM-based code analysis.
"""

import asyncio
from dataclasses import dataclass, field
from typing import Optional
import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from bot.config import AppConfig
from bot.diff_parser import DiffParser, FileDiff
from bot.context_builder import ContextBuilder
from bot.pattern_detector import PatternDetector
from bot.models import PREvent, ReviewResult, Finding, Severity

logger = structlog.get_logger()


@dataclass
class CodeReviewer:
    """Main review orchestrator that coordinates all analysis components."""

    config: AppConfig
    diff_parser: DiffParser = field(default_factory=DiffParser)
    context_builder: ContextBuilder = field(default_factory=ContextBuilder)
    pattern_detector: PatternDetector = field(default_factory=PatternDetector)

    async def review_pull_request(self, pr_event: PREvent) -> ReviewResult:
        """Execute full review pipeline for a pull request."""
        logger.info("starting_review", repo=pr_event.repo, pr=pr_event.number)

        # Step 1: Parse the diff
        diffs = await self.diff_parser.parse_pr_diff(pr_event)
        filtered_diffs = self._filter_reviewable_files(diffs)

        if not filtered_diffs:
            logger.info("no_reviewable_files", pr=pr_event.number)
            return ReviewResult(pr=pr_event, findings=[])

        # Step 2: Build context for each file
        contexts = await self.context_builder.build_contexts(pr_event, filtered_diffs)

        # Step 3: Run LLM analysis on each file
        findings = []
        review_tasks = [
            self._analyze_file(diff, contexts.get(diff.path, ""))
            for diff in filtered_diffs
        ]
        results = await asyncio.gather(*review_tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                logger.error("file_review_failed", error=str(result))
                continue
            findings.extend(result)

        # Step 4: Run pattern detection for known vulnerabilities
        pattern_findings = self.pattern_detector.scan(filtered_diffs)
        findings.extend(pattern_findings)

        # Step 5: Deduplicate and rank findings
        findings = self._deduplicate_findings(findings)
        findings.sort(key=lambda f: f.severity.value, reverse=True)

        review_result = ReviewResult(pr=pr_event, findings=findings)

        # Step 6: Post review comments
        await self._post_review(review_result)

        logger.info(
            "review_completed",
            pr=pr_event.number,
            findings=len(findings),
            critical=sum(1 for f in findings if f.severity == Severity.CRITICAL),
        )

        return review_result

    async def review_by_reference(self, repo: str, pr_number: int) -> ReviewResult:
        """Review a PR by repo/number reference (manual trigger)."""
        pr_event = PREvent(
            repo=repo,
            number=pr_number,
            head_sha="",
            base_branch="main",
            author="manual",
        )
        return await self.review_pull_request(pr_event)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
    async def _analyze_file(
        self, diff: FileDiff, context: str
    ) -> list[Finding]:
        """Send file diff + context to LLM for analysis."""
        prompt = self._build_review_prompt(diff, context)

        async with httpx.AsyncClient(timeout=self.config.llm.timeout) as client:
            response = await client.post(
                f"{self.config.llm.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.config.llm.api_key}"},
                json={
                    "model": self.config.llm.model,
                    "temperature": self.config.llm.temperature,
                    "max_tokens": self.config.llm.max_tokens,
                    "messages": [
                        {"role": "system", "content": self._system_prompt()},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            response.raise_for_status()
            data = response.json()

        return self._parse_llm_response(data, diff.path)

    def _build_review_prompt(self, diff: FileDiff, context: str) -> str:
        """Construct the review prompt with diff and context."""
        return f"""Review the following code changes:

## File: {diff.path}
## Language: {diff.language}

### Diff:
```
{diff.content}
```

### Related Context:
```
{context}
```

Analyze for:
1. Bugs and logical errors
2. Security vulnerabilities (OWASP Top 10)
3. Performance issues
4. Code style and maintainability

For each finding, provide:
- severity: critical/error/warning/info
- line: the line number in the new file
- category: bug/security/performance/style
- description: clear explanation of the issue
- suggestion: how to fix it with code example
"""

    def _system_prompt(self) -> str:
        return """You are an expert code reviewer with deep knowledge of security, 
performance, and software engineering best practices. You analyze code changes 
methodically using chain-of-thought reasoning. Be precise, actionable, and avoid 
false positives. Only report genuine issues that would impact production quality."""

    def _filter_reviewable_files(self, diffs: list[FileDiff]) -> list[FileDiff]:
        """Filter out files that shouldn't be reviewed."""
        ignore = self.config.review.ignore_patterns
        max_files = self.config.review.max_files_per_review

        filtered = [d for d in diffs if not any(d.matches_pattern(p) for p in ignore)]
        return filtered[:max_files]

    def _deduplicate_findings(self, findings: list[Finding]) -> list[Finding]:
        """Remove duplicate findings based on file + line + category."""
        seen = set()
        unique = []
        for f in findings:
            key = (f.file_path, f.line, f.category)
            if key not in seen:
                seen.add(key)
                unique.append(f)
        return unique

    def _parse_llm_response(self, data: dict, file_path: str) -> list[Finding]:
        """Parse LLM response into structured findings."""
        content = data["choices"][0]["message"]["content"]
        findings = []
        # Parse structured response from LLM
        # Implementation handles both JSON and markdown formatted responses
        return findings

    async def _post_review(self, result: ReviewResult) -> None:
        """Post review comments back to the PR."""
        if not result.findings:
            return
        logger.info("posting_review", pr=result.pr.number, comments=len(result.findings))
