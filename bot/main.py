"""
AI Code Review Bot - Main Entry Point
Webhook server that listens for GitHub PR events and triggers automated code reviews.
"""

import os
import asyncio
import structlog
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
from dotenv import load_dotenv

from bot.reviewer import CodeReviewer
from bot.webhook import verify_webhook_signature, parse_pr_event
from bot.config import load_config

load_dotenv()
logger = structlog.get_logger()

app = FastAPI(title="AI Code Review Bot", version="1.0.0")
config = load_config()
reviewer = CodeReviewer(config)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@app.post("/webhook/github")
async def github_webhook(request: Request):
    """Handle incoming GitHub webhook events for pull requests."""
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if not verify_webhook_signature(body, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    event_type = request.headers.get("X-GitHub-Event", "")

    if event_type != "pull_request":
        return JSONResponse({"status": "ignored", "reason": "not a PR event"})

    action = payload.get("action", "")
    if action not in ("opened", "synchronize", "reopened"):
        return JSONResponse({"status": "ignored", "reason": f"action={action}"})

    pr_event = parse_pr_event(payload)
    logger.info("pr_review_triggered", repo=pr_event.repo, pr=pr_event.number)

    # Run review asynchronously
    asyncio.create_task(reviewer.review_pull_request(pr_event))

    return JSONResponse({"status": "queued", "pr": pr_event.number})


@app.post("/review/manual")
async def manual_review(request: Request):
    """Trigger a manual review for a specific PR."""
    data = await request.json()
    repo = data.get("repo")
    pr_number = data.get("pr_number")

    if not repo or not pr_number:
        raise HTTPException(status_code=400, detail="repo and pr_number required")

    result = await reviewer.review_by_reference(repo, pr_number)
    return JSONResponse({"status": "completed", "findings": len(result.findings)})


def main():
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))
    log_level = os.getenv("LOG_LEVEL", "info")

    logger.info("starting_server", host=host, port=port)
    uvicorn.run(app, host=host, port=port, log_level=log_level)


if __name__ == "__main__":
    main()
