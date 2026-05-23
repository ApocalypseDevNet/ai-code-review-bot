"""
Configuration loader for the code review bot.
"""

import os
from dataclasses import dataclass, field
from typing import Optional
import yaml


@dataclass
class LLMConfig:
    model: str = "mimo-v2.5-reasoning"
    base_url: str = "https://api.xiaomimimo.com/v1"
    api_key: str = ""
    temperature: float = 0.1
    max_tokens: int = 4096
    timeout: int = 30
    retry_attempts: int = 3


@dataclass
class ReviewConfig:
    severity_threshold: str = "warning"
    max_files_per_review: int = 50
    languages: list[str] = field(default_factory=lambda: ["python", "javascript", "typescript"])
    ignore_patterns: list[str] = field(default_factory=lambda: ["*.min.js", "*.lock"])


@dataclass
class SecurityConfig:
    scan_dependencies: bool = True
    check_secrets: bool = True
    owasp_top_10: bool = True


@dataclass
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    review: ReviewConfig = field(default_factory=ReviewConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)


def load_config(config_path: str = "config.yaml") -> AppConfig:
    """Load configuration from YAML file and environment variables."""
    config = AppConfig()

    if os.path.exists(config_path):
        with open(config_path) as f:
            data = yaml.safe_load(f)

        if "llm" in data:
            for key, value in data["llm"].items():
                if hasattr(config.llm, key):
                    setattr(config.llm, key, value)

        if "review" in data:
            for key, value in data["review"].items():
                if hasattr(config.review, key):
                    setattr(config.review, key, value)

        if "security" in data:
            for key, value in data["security"].items():
                if hasattr(config.security, key):
                    setattr(config.security, key, value)

    # Override with environment variables
    config.llm.api_key = os.getenv("LLM_API_KEY", config.llm.api_key)
    config.llm.base_url = os.getenv("LLM_BASE_URL", config.llm.base_url)
    config.llm.model = os.getenv("LLM_MODEL", config.llm.model)

    return config
