# Lines of Code (LOC) Report

This report tracks meaningful, non-blank lines of code across PricePilot, measured by `scripts/count_loc.py`.

Excluded directories and files: `node_modules`, `.venv`, `dist`, `build`, `coverage`, lockfiles, and generated artifacts.

| Component | Target LOC | Current LOC |
|---|---:|---:|
| Frontend | 18,000 | 3,242 |
| Backend | 18,000 | 4,670 |
| AI/ML engine | 15,000 | 445 |
| Data engineering | 10,000 | 404 |
| Price intelligence | 10,000 | 0 |
| User and admin systems | 8,000 | 0 |
| Tests and automation | 9,000 | 1,148 |
| Infrastructure | 5,000 | 590 |
| Documentation and tooling | 7,000 | 340 |
| **TOTAL** | **100,000** | **10,839** |

*Measured prior to PR #19 documentation additions across 174 tracked files via `python scripts/count_loc.py`.*
