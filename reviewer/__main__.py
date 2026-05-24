import asyncio
import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from .orchestrator import ReviewOrchestrator
from .scanner import get_diff_from_git

console = Console()


@click.command()
@click.option("--diff", help="Git diff range (e.g. HEAD~1..HEAD)")
@click.option("--pr", "pr_ref", help="GitHub PR (owner/repo#123)")
@click.option("--file", "diff_file", help="Path to diff file")
@click.option("--provider", default="mimo", help="LLM provider")
def main(diff, pr_ref, diff_file, provider):
    """AI Code Review Bot — Multi-agent code analysis."""
    asyncio.run(_run(diff, pr_ref, diff_file, provider))


async def _run(diff, pr_ref, diff_file, provider):
    orchestrator = ReviewOrchestrator(provider=provider)
    try:
        if pr_ref:
            import os
            repo, num = pr_ref.rsplit("#", 1)
            token = os.getenv("GITHUB_TOKEN", "")
            result = await orchestrator.review_pr(repo, int(num), token)
        elif diff_file:
            with open(diff_file) as f:
                result = await orchestrator.review_diff(f.read())
        elif diff:
            base, head = diff.split("..")
            diff_text = get_diff_from_git(base, head)
            result = await orchestrator.review_diff(diff_text)
        else:
            diff_text = get_diff_from_git()
            result = await orchestrator.review_diff(diff_text)

        # Display results
        table = Table(title="Code Review Results")
        table.add_column("Severity", style="bold")
        table.add_column("File", style="cyan")
        table.add_column("Issue")
        emoji = {"critical": "🔴", "warning": "🟡", "suggestion": "💡", "positive": "✅"}

        for issue in result.issues:
            loc = f"{issue.file}:{issue.line}" if issue.line else issue.file
            table.add_row(
                f"{emoji[issue.severity.value]} {issue.severity.value}",
                loc,
                issue.title,
            )

        console.print(table)
        console.print(Panel(result.summary, title="Summary"))
        console.print(f"Time: {result.execution_time}s | Files: {result.files_reviewed}")
    finally:
        await orchestrator.close()


if __name__ == "__main__":
    main()
