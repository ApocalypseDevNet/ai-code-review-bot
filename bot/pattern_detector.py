"""
Pattern Detector - Static analysis for known vulnerability patterns.
"""

import re
from dataclasses import dataclass
from typing import Callable

from bot.diff_parser import FileDiff
from bot.models import Finding, Severity


@dataclass
class SecurityPattern:
    """A known security vulnerability pattern."""
    name: str
    pattern: re.Pattern
    severity: Severity
    category: str
    description: str
    languages: list[str]


# Known vulnerability patterns
SECURITY_PATTERNS = [
    SecurityPattern(
        name="hardcoded_secret",
        pattern=re.compile(
            r"(?:password|secret|api_key|token)\s*=\s*['\"][^'\"]{8,}['\"]",
            re.IGNORECASE,
        ),
        severity=Severity.CRITICAL,
        category="security",
        description="Hardcoded secret detected. Use environment variables instead.",
        languages=["python", "javascript", "typescript"],
    ),
    SecurityPattern(
        name="sql_injection",
        pattern=re.compile(r"f['\"].*(?:SELECT|INSERT|UPDATE|DELETE).*\{"),
        severity=Severity.CRITICAL,
        category="security",
        description="Potential SQL injection via string formatting. Use parameterized queries.",
        languages=["python"],
    ),
    SecurityPattern(
        name="eval_usage",
        pattern=re.compile(r"\beval\s*\("),
        severity=Severity.ERROR,
        category="security",
        description="Use of eval() is dangerous and can lead to code injection.",
        languages=["python", "javascript"],
    ),
    SecurityPattern(
        name="insecure_http",
        pattern=re.compile(r"http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0)"),
        severity=Severity.WARNING,
        category="security",
        description="Insecure HTTP URL detected. Use HTTPS for external connections.",
        languages=["python", "javascript", "typescript", "go"],
    ),
    SecurityPattern(
        name="shell_injection",
        pattern=re.compile(r"(?:os\.system|subprocess\.call)\s*\(.*\+"),
        severity=Severity.CRITICAL,
        category="security",
        description="Potential shell injection via string concatenation. Use subprocess with list args.",
        languages=["python"],
    ),
    SecurityPattern(
        name="xss_innerhtml",
        pattern=re.compile(r"\.innerHTML\s*="),
        severity=Severity.ERROR,
        category="security",
        description="Direct innerHTML assignment can lead to XSS. Use textContent or sanitize input.",
        languages=["javascript", "typescript"],
    ),
]


class PatternDetector:
    """Detects known vulnerability patterns in code diffs."""

    def __init__(self, patterns: list[SecurityPattern] = None):
        self.patterns = patterns or SECURITY_PATTERNS

    def scan(self, diffs: list[FileDiff]) -> list[Finding]:
        """Scan all diffs for known vulnerability patterns."""
        findings = []

        for diff in diffs:
            file_findings = self._scan_file(diff)
            findings.extend(file_findings)

        return findings

    def _scan_file(self, diff: FileDiff) -> list[Finding]:
        """Scan a single file diff for patterns."""
        findings = []
        lines = diff.content.split("\n")

        for pattern in self.patterns:
            if diff.language not in pattern.languages:
                continue

            for i, line in enumerate(lines, 1):
                if line.startswith("+") and pattern.pattern.search(line):
                    findings.append(Finding(
                        file_path=diff.path,
                        line=i,
                        severity=pattern.severity,
                        category=pattern.category,
                        description=f"[{pattern.name}] {pattern.description}",
                        suggestion=self._get_fix_suggestion(pattern.name),
                        code_snippet=line.lstrip("+").strip(),
                    ))

        return findings

    def _get_fix_suggestion(self, pattern_name: str) -> str:
        """Get fix suggestion for a known pattern."""
        suggestions = {
            "hardcoded_secret": "Move secrets to environment variables: os.getenv('SECRET_KEY')",
            "sql_injection": "Use parameterized queries: cursor.execute('SELECT * FROM t WHERE id = %s', (id,))",
            "eval_usage": "Replace eval() with ast.literal_eval() for data parsing, or use a proper parser",
            "insecure_http": "Replace http:// with https:// for all external URLs",
            "shell_injection": "Use subprocess.run(['cmd', arg1, arg2]) with list arguments",
            "xss_innerhtml": "Use element.textContent = value or sanitize with DOMPurify",
        }
        return suggestions.get(pattern_name, "Review and fix the identified issue")
