"""
Webhook utilities - Signature verification and event parsing.
"""

import hashlib
import hmac
import os
from bot.models import PREvent


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """Verify GitHub webhook signature using HMAC-SHA256."""
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if not secret:
        return False

    expected = "sha256=" + hmac.new(
        secret.encode(), payload, hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


def parse_pr_event(payload: dict) -> PREvent:
    """Parse a GitHub pull request webhook payload into a PREvent."""
    pr = payload.get("pull_request", {})
    repo = payload.get("repository", {}).get("full_name", "")

    return PREvent(
        repo=repo,
        number=pr.get("number", 0),
        head_sha=pr.get("head", {}).get("sha", ""),
        base_branch=pr.get("base", {}).get("ref", "main"),
        author=pr.get("user", {}).get("login", "unknown"),
        title=pr.get("title", ""),
        body=pr.get("body", ""),
    )
