import re
from pathlib import Path
from .models import FileDiff


LANG_MAP = {
    ".py": "python", ".ts": "typescript", ".tsx": "typescript",
    ".js": "javascript", ".jsx": "javascript", ".go": "go",
    ".rs": "rust", ".java": "java", ".rb": "ruby",
    ".sql": "sql", ".yaml": "yaml", ".yml": "yaml",
}


def parse_diff(diff_text: str) -> list[FileDiff]:
    """Parse unified diff format into FileDiff objects."""
    files = []
    current_file = None

    for line in diff_text.split("\n"):
        if line.startswith("diff --git"):
            if current_file:
                files.append(current_file)
            match = re.search(r"b/(.+)$", line)
            path = match.group(1) if match else "unknown"
            ext = Path(path).suffix
            current_file = FileDiff(
                file_path=path,
                language=LANG_MAP.get(ext, "unknown"),
            )
        elif line.startswith("+") and not line.startswith("+++"):
            if current_file:
                current_file.additions.append(line[1:])
        elif line.startswith("-") and not line.startswith("---"):
            if current_file:
                current_file.deletions.append(line[1:])

    if current_file:
        files.append(current_file)
    return files


def get_diff_from_git(base_ref: str = "HEAD~1", head_ref: str = "HEAD") -> str:
    """Get diff between two git refs."""
    import subprocess
    result = subprocess.run(
        ["git", "diff", f"{base_ref}..{head_ref}"],
        capture_output=True, text=True, cwd=".",
    )
    return result.stdout
