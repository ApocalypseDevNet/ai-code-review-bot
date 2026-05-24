import time
import logging
from .models import FileDiff, ReviewResult
from .llm import LLMClient
from .agents import ReviewAgents
from .scanner import parse_diff
from .store import ReviewStore

logger = logging.getLogger(__name__)


class ReviewOrchestrator:
    def __init__(self, provider: str = "mimo", db_path: str = "./data/reviews.db"):
        self.llm = LLMClient(provider)
        self.agents = ReviewAgents(self.llm)
        self.store = ReviewStore(db_path)

    async def review_diff(self, diff_text: str, pr_url: str = None) -> ReviewResult:
        start = time.time()
        files = parse_diff(diff_text)

        if not files:
            return ReviewResult(summary="No changes found in diff.", pr_url=pr_url)

        logger.info(f"Reviewing {len(files)} files")

        # Run all scanners in parallel
        import asyncio
        security, performance, quality = await asyncio.gather(
            self.agents.security_scan(files),
            self.agents.performance_scan(files),
            self.agents.quality_scan(files),
        )

        all_issues = security + performance + quality
        all_issues.sort(key=lambda i: (
            {"critical": 0, "warning": 1, "suggestion": 2, "positive": 3}[i.severity.value]
        ))

        result = ReviewResult(
            pr_url=pr_url,
            files_reviewed=len(files),
            issues=all_issues,
            summary=self._build_summary(all_issues, len(files)),
            execution_time=round(time.time() - start, 2),
        )

        self.store.save_review(result)
        return result

    async def review_pr(self, repo: str, pr_number: int, github_token: str) -> ReviewResult:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files",
                headers={"Authorization": f"token {github_token}", "Accept": "application/vnd.github.v3+json"},
            )
            resp.raise_for_status()
            files_data = resp.json()

        diff_text = ""
        for f in files_data:
            if f.get("patch"):
                diff_text += f"diff --git a/{f['filename']} b/{f['filename']}\n"
                diff_text += f"--- a/{f['filename']}\n+++ b/{f['filename']}\n"
                diff_text += f["patch"] + "\n"

        pr_url = f"https://github.com/{repo}/pull/{pr_number}"
        return await self.review_diff(diff_text, pr_url)

    def _build_summary(self, issues, files_count):
        critical = sum(1 for i in issues if i.severity.value == "critical")
        warning = sum(1 for i in issues if i.severity.value == "warning")
        suggestion = sum(1 for i in issues if i.severity.value == "suggestion")
        positive = sum(1 for i in issues if i.severity.value == "positive")
        return (
            f"Reviewed {files_count} files. Found {critical} critical, {warning} warnings, "
            f"{suggestion} suggestions, {positive} positive patterns."
        )

    async def close(self):
        await self.llm.close()
        self.store.close()
