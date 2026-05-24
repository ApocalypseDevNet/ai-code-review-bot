# AI Code Review Bot

Automated multi-agent code review pipeline powered by LLM reasoning. Analyzes pull requests for security vulnerabilities, performance bottlenecks, code quality issues, and generates actionable fix suggestions.

## Architecture

```
┌──────────────────────────────────────────────┐
│            PR Webhook / CLI Trigger           │
├──────────────────────────────────────────────┤
│              Code Review Orchestrator          │
│       (Diff Parser → Router → Aggregator)     │
├──────────┬──────────┬──────────┬──────────────┤
│ Security │ Perf     │ Quality  │ Fix          │
│ Scanner  │ Analyzer │ Checker  │ Suggester    │
├──────────┴──────────┴──────────┴──────────────┤
│          LLM Reasoning Layer                   │
│       (MiMo V2.5 / Claude / GPT)             │
└──────────────────────────────────────────────┘
```

## Features

- **Security Scanning** — SQL injection, XSS, auth bypass, secrets exposure, dependency vulnerabilities
- **Performance Analysis** — N+1 queries, memory leaks, blocking I/O, algorithmic complexity
- **Code Quality** — Naming conventions, code duplication, error handling, SOLID principles
- **Fix Suggestions** — Auto-generated patches with explanations for each issue found
- **Multi-language** — Python, TypeScript, Go, Rust, Java support
- **GitHub Integration** — Posts review comments directly on PRs via GitHub API
- **CLI Mode** — Review local diffs without GitHub

## Quick Start

```bash
pip install -r requirements.txt

# Review a local diff
python -m reviewer --diff HEAD~1..HEAD

# Review a GitHub PR
python -m reviewer --pr owner/repo#123

# Start webhook server for auto-review
python -m reviewer.server --port 8080
```

## Configuration

```env
MIMO_API_KEY=your_key
GITHUB_TOKEN=ghp_xxx
REVIEW_SECURITY=true
REVIEW_PERFORMANCE=true
REVIEW_QUALITY=true
MIN_SEVERITY=warning
```

## Tech Stack

- Python 3.11+, asyncio, Pydantic
- LLM: MiMo V2.5 (primary), Claude Sonnet (security), DeepSeek (fix generation)
- GitHub REST API for PR integration
- Next.js dashboard for review history

## License

MIT
