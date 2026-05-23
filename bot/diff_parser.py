"""
Diff Parser - Extracts and structures PR diffs for analysis.
"""

import re
from dataclasses import dataclass
from typing import Optional
import fnmatch


@dataclass
class FileDiff:
    """Represents a single file's diff content."""
    path: str
    content: str
    language: str
    additions: int = 0
    deletions: int = 0

    def matches_pattern(self, pattern: str) -> bool:
        return fnmatch.fnmatch(self.path, pattern)


LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".rb": "ruby",
    ".cpp": "cpp",
    ".c": "c",
    ".cs": "csharp",
}


class DiffParser:
    """Parses unified diff format into structured FileDiff objects."""

    def __init__(self):
        self.file_pattern = re.compile(r"^diff --git a/(.*) b/(.*)")
        self.hunk_pattern = re.compile(r"^@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@")

    async def parse_pr_diff(self, pr_event) -> list[FileDiff]:
        """Fetch and parse the PR diff from GitHub API."""
        import httpx
        import os

        url = f"https://api.github.com/repos/{pr_event.repo}/pulls/{pr_event.number}"
        headers = {
            "Authorization": f"token {os.getenv('GITHUB_TOKEN')}",
            "Accept": "application/vnd.github.v3.diff",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()

        return self.parse_unified_diff(response.text)

    def parse_unified_diff(self, diff_text: str) -> list[FileDiff]:
        """Parse a unified diff string into FileDiff objects."""
        files = []
        current_file = None
        current_content = []
        additions = 0
        deletions = 0

        for line in diff_text.split("\n"):
            file_match = self.file_pattern.match(line)
            if file_match:
                if current_file:
                    ext = "." + current_file.rsplit(".", 1)[-1] if "." in current_file else ""
                    files.append(FileDiff(
                        path=current_file,
                        content="\n".join(current_content),
                        language=LANGUAGE_MAP.get(ext, "unknown"),
                        additions=additions,
                        deletions=deletions,
                    ))
                current_file = file_match.group(2)
                current_content = []
                additions = 0
                deletions = 0
            elif current_file:
                current_content.append(line)
                if line.startswith("+") and not line.startswith("+++"):
                    additions += 1
                elif line.startswith("-") and not line.startswith("---"):
                    deletions += 1

        if current_file:
            ext = "." + current_file.rsplit(".", 1)[-1] if "." in current_file else ""
            files.append(FileDiff(
                path=current_file,
                content="\n".join(current_content),
                language=LANGUAGE_MAP.get(ext, "unknown"),
                additions=additions,
                deletions=deletions,
            ))

        return files
