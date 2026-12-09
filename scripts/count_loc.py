#!/usr/bin/env python3
"""Accurate meaningful non-blank LOC counter for PricePilot."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    ".vite",
    "htmlcov",
}

EXCLUDED_FILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "uv.lock",
}

COUNTED_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".css",
    ".scss",
    ".html",
    ".sql",
    ".yml",
    ".yaml",
    ".json",
    ".md",
    ".sh",
    ".ps1",
    ".tf",
    ".conf",
    ".ini",
    ".toml",
}

SPECIAL_FILENAMES = {"Dockerfile", "Makefile", ".env.example"}


def categorize_path(rel_path: Path) -> str:
    parts = rel_path.parts
    if not parts:
        return "Documentation and tooling"
    top = parts[0]
    if "tests" in parts or rel_path.name.startswith("test_") or ".test." in rel_path.name or ".spec." in rel_path.name:
        return "Tests and automation"
    if top == "frontend":
        return "Frontend"
    if top == "backend":
        return "Backend"
    if top == "ai-engine":
        return "AI/ML engine"
    if top == "data-engine":
        return "Data engineering"
    if top == "infrastructure" or top == ".github" or rel_path.name == "docker-compose.yml":
        return "Infrastructure"
    if top in {"docs", "scripts"} or rel_path.suffix == ".md":
        return "Documentation and tooling"
    return "Documentation and tooling"


def count_non_blank_lines(file_path: Path) -> int:
    try:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if line.strip())


def scan_repo() -> dict[str, object]:
    by_category: dict[str, int] = defaultdict(int)
    by_extension: dict[str, int] = defaultdict(int)
    file_count = 0

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if rel.name in EXCLUDED_FILES:
            continue
        if path.suffix.lower() not in COUNTED_EXTENSIONS and path.name not in SPECIAL_FILENAMES:
            continue

        loc = count_non_blank_lines(path)
        if loc == 0:
            continue

        file_count += 1
        category = categorize_path(rel)
        by_category[category] += loc
        ext = path.suffix.lower() or path.name
        by_extension[ext] += loc

    total = sum(by_category.values())
    return {
        "total_loc": total,
        "total_files": file_count,
        "by_category": dict(sorted(by_category.items(), key=lambda item: -item[1])),
        "by_extension": dict(sorted(by_extension.items(), key=lambda item: -item[1])),
    }


if __name__ == "__main__":
    report = scan_repo()
    print(json.dumps(report, indent=2))
