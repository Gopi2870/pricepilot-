"""Tests for Phase 22 repository security hygiene scanner."""

import sys
from pathlib import Path

SCRIPTS_ROOT = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_ROOT))

from security_audit import scan_directory  # noqa: E402


def test_security_audit_flags_secret_patterns_and_passes_clean_repo(tmp_path: Path) -> None:
    clean_file = tmp_path / "config.py"
    clean_file.write_text('API_KEY = "placeholder_dev_only"\n', encoding="utf-8")
    assert scan_directory(tmp_path) == []

    bad_file = tmp_path / "leaked.py"
    bad_file.write_text('AWS_KEY = "AKIA1234567890ABCDEF"\n', encoding="utf-8")
    findings = scan_directory(tmp_path)
    assert len(findings) == 1
    assert findings[0].rule_id == "aws_access_key"
    assert findings[0].file_path == "leaked.py"

    # Real workspace scan should also return 0 findings
    repo_root = Path(__file__).resolve().parents[2]
    assert scan_directory(repo_root) == []
