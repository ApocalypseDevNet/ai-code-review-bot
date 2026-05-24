import pytest
from reviewer.models import Issue, Severity, Category, ReviewResult, FileDiff
from reviewer.scanner import parse_diff


class TestModels:
    def test_issue_creation(self):
        issue = Issue(
            file="app.py", line=10, severity=Severity.CRITICAL,
            category=Category.SECURITY, title="SQL Injection",
            description="User input directly in query",
        )
        assert issue.severity == Severity.CRITICAL

    def test_review_result_markdown(self):
        result = ReviewResult(
            files_reviewed=3,
            issues=[Issue(
                file="main.py", line=5, severity=Severity.WARNING,
                category=Category.QUALITY, title="Missing type hints",
                description="Function lacks return type",
            )],
            summary="1 warning found",
        )
        md = result.to_markdown()
        assert "Code Review" in md
        assert "Missing type hints" in md


class TestScanner:
    def test_parse_diff(self):
        diff = '''diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,4 @@
+import os
 def hello():
+    print("world")
     pass'''
        files = parse_diff(diff)
        assert len(files) == 1
        assert files[0].file_path == "app.py"
        assert files[0].language == "python"
        assert len(files[0].additions) == 2


class TestStore:
    def test_save_and_stats(self, tmp_path):
        from reviewer.store import ReviewStore
        store = ReviewStore(str(tmp_path / "test.db"))
        result = ReviewResult(files_reviewed=1, summary="test", execution_time=1.5)
        store.save_review(result)
        stats = store.get_stats()
        assert stats["total_reviews"] == 1
        store.close()
