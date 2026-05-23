"""
Context Builder - Gathers surrounding code context for better LLM analysis.
"""

import os
from dataclasses import dataclass
from typing import Optional
import httpx
import structlog

from bot.diff_parser import FileDiff

logger = structlog.get_logger()


@dataclass
class FileContext:
    """Context information for a file being reviewed."""
    imports: list[str]
    related_files: list[str]
    type_definitions: str
    full_file_content: str


class ContextBuilder:
    """Builds rich context around changed files for more accurate LLM reviews."""

    def __init__(self):
        self.max_context_tokens = 2000
        self.import_patterns = {
            "python": r"^(?:from|import)\s+(\S+)",
            "javascript": r"(?:import|require)\s*\(?['\"]([^'\"]+)",
            "typescript": r"(?:import|require)\s*\(?['\"]([^'\"]+)",
            "go": r"\"([^\"]+)\"",
            "rust": r"use\s+([^;]+)",
        }

    async def build_contexts(
        self, pr_event, diffs: list[FileDiff]
    ) -> dict[str, str]:
        """Build context for all files in the PR."""
        contexts = {}

        for diff in diffs:
            try:
                context = await self._build_single_context(pr_event, diff)
                contexts[diff.path] = context
            except Exception as e:
                logger.warning("context_build_failed", file=diff.path, error=str(e))
                contexts[diff.path] = ""

        return contexts

    async def _build_single_context(self, pr_event, diff: FileDiff) -> str:
        """Build context for a single file."""
        parts = []

        # Get the full file content from the PR head
        full_content = await self._fetch_file_content(
            pr_event.repo, diff.path, pr_event.head_sha
        )
        if full_content:
            parts.append(f"# Full file ({diff.path}):\n{full_content[:3000]}")

        # Extract imports and find related files
        imports = self._extract_imports(diff.content, diff.language)
        if imports:
            parts.append(f"# Imports: {', '.join(imports)}")

        return "\n\n".join(parts)

    async def _fetch_file_content(
        self, repo: str, path: str, ref: str
    ) -> Optional[str]:
        """Fetch file content from GitHub at a specific ref."""
        url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
        headers = {
            "Authorization": f"token {os.getenv('GITHUB_TOKEN')}",
            "Accept": "application/vnd.github.v3.raw",
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    return response.text
        except Exception:
            pass
        return None

    def _extract_imports(self, content: str, language: str) -> list[str]:
        """Extract import statements from file content."""
        import re

        pattern = self.import_patterns.get(language)
        if not pattern:
            return []

        imports = []
        for line in content.split("\n"):
            match = re.search(pattern, line)
            if match:
                imports.append(match.group(1))

        return imports[:20]  # Limit to avoid token overflow
