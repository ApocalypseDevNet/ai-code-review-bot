from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional
from datetime import datetime
import uuid


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    SUGGESTION = "suggestion"
    POSITIVE = "positive"


class Category(str, Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    QUALITY = "quality"
    STYLE = "style"


class Issue(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    file: str
    line: Optional[int] = None
    severity: Severity
    category: Category
    title: str
    description: str
    suggestion: Optional[str] = None
    code_snippet: Optional[str] = None
    fix_code: Optional[str] = None


class FileDiff(BaseModel):
    file_path: str
    additions: list[str] = Field(default_factory=list)
    deletions: list[str] = Field(default_factory=list)
    full_content: Optional[str] = None
    language: str = "unknown"


class ReviewResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    pr_url: Optional[str] = None
    files_reviewed: int = 0
    issues: list[Issue] = Field(default_factory=list)
    summary: str = ""
    total_tokens: int = 0
    execution_time: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def critical_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.CRITICAL)

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == Severity.WARNING)

    def to_markdown(self) -> str:
        lines = [f"## Code Review — {len(self.issues)} issues found\n"]
        lines.append(f"Files reviewed: {self.files_reviewed} | Tokens: {self.total_tokens}\n")

        for sev in [Severity.CRITICAL, Severity.WARNING, Severity.SUGGESTION, Severity.POSITIVE]:
            issues = [i for i in self.issues if i.severity == sev]
            if not issues:
                continue
            emoji = {"critical": "🔴", "warning": "🟡", "suggestion": "💡", "positive": "✅"}
            lines.append(f"### {emoji[sev.value]} {sev.value.upper()} ({len(issues)})\n")
            for issue in issues:
                loc = f"`{issue.file}:{issue.line}`" if issue.line else f"`{issue.file}`"
                lines.append(f"- **{issue.title}** — {loc}")
                lines.append(f"  {issue.description}")
                if issue.fix_code:
                    lines.append(f"  ```\n  {issue.fix_code}\n  ```")
                lines.append("")

        if self.summary:
            lines.append(f"### Summary\n{self.summary}")
        return "\n".join(lines)
