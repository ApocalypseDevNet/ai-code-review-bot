from setuptools import setup, find_packages

setup(
    name="ai-code-review-bot",
    version="1.0.0",
    description="Multi-agent AI code review pipeline",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=["openai>=1.30.0", "httpx>=0.27.0", "pydantic>=2.7.0", "rich>=13.7.0", "click>=8.1.0"],
    entry_points={"console_scripts": ["review-code=reviewer.__main__:main"]},
)
