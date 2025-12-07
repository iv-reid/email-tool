"""Setup configuration for Gmail Triage"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

# Read requirements
requirements = []
with open('requirements.txt') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#'):
            requirements.append(line)

setup(
    name="gmail-triage",
    version="1.0.0",
    author="Gmail Triage Team",
    author_email="your-email@example.com",
    description="AI-powered Gmail email triage using Ollama LLM with MCP integration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/gmail-triage",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/gmail-triage/issues",
        "Source": "https://github.com/yourusername/gmail-triage",
        "Documentation": "https://github.com/yourusername/gmail-triage/blob/main/README.md",
    },
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Communications :: Email",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "ivai-gmail=gmail_triage.cli.main:main",
            "ivai-gmail-mcp=gmail_triage.mcp_server:main",
            "ivai-gmail-mcp-monitor=gmail_triage.mcp_server:main_with_monitor",
        ],
    },
    include_package_data=True,
    package_data={
        "gmail_triage": ["py.typed"],
    },
    zip_safe=False,
    keywords="gmail, email, triage, ollama, llm, mcp, claude",
)
