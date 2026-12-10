"""Repository secret-pattern and config hygiene scanner."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

SCAN_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".yml",
    ".yaml",
    ".json",
    ".tf",
    ".conf",
    ".env",
    ".example",
    ".sh",
}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("stripe_live_key", re.compile(r"sk_live_[0-9a-zA-Z]{16,}")),
    ("github_pat", re.compile(r"ghp_[0-9a-zA-Z]{20,}")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


@dataclass(frozen=True)
class SecurityFinding:
    """Single security hygiene finding discovered in a scanned file."""

    file_path: str
    line_number: int
    rule_id: str


def scan_directory(root: Path) -> list[SecurityFinding]:
    """Scan eligible source and configuration files under root for secret patterns."""
    findings: list[SecurityFinding] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        if path.name == "security_audit.py" or path.name.startswith("test_"):
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for idx, line in enumerate(text.splitlines(), start=1):
            for rule_id, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        SecurityFinding(
                            file_path=str(path.relative_to(root)),
                            line_number=idx,
                            rule_id=rule_id,
                        )
                    )
    return findings


def main() -> int:
    """CLI entrypoint returning non-zero if any secret pattern is found."""
    repo_root = Path(__file__).resolve().parents[1]
    findings = scan_directory(repo_root)
    if findings:
        for finding in findings:
            print(f"[SECURITY] {finding.rule_id}: {finding.file_path}:{finding.line_number}")
        return 1
    print("Security audit passed: 0 secret patterns detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
