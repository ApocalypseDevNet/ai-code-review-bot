"""
Data models for the code review bot.
"""

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional


class Severity(IntEnum):
    INFO = 1
    WARNING = 2
    ERROR = 3
    CRITICAL = 4


@dataclass
class PREvent:
    """Represents a pull request event from GitHub."""
    repo: str
    number: int
    head_sha: str
    base_branch: str
    author: str
    title: str = ""
    body: str = ""


@dataclass
class Finding:
    """A single review finding/issue."""
    file_path: str
    line: int
    severity: Severity
    category: str  # bug, security, performance, style
    description: str
    suggestion: str
    code_snippet: str = ""


@dataclass
class ReviewResult:
    """Complete review result for a PR."""
    pr: PREvent
    findings: list[Finding] = field(default_factory=list)

    @property
    def has_critical(self) -> bool:
        return any(f.severity == Severity.CRITICAL for f in self.findings)

    @property
    def summary(self) -> str:
        counts = {}
        for f in self.findings:
            counts[f.severity.name] = counts.get(f.severity.name, 0) + 1
        parts = [f"{v} {k.lower()}" for k, v in sorted(counts.items(), reverse=True)]
        return f"Found {len(self.findings)} issues: {', '.join(parts)}"
