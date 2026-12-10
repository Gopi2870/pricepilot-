# Lines of Code (LOC) Report

This report tracks meaningful, non-blank lines of code across PricePilot, measured by `scripts/count_loc.py`.

Excluded directories and files: `node_modules`, `.venv`, `dist`, `build`, `coverage`, lockfiles, and generated artifacts.

| Component | Target LOC | Current LOC |
|---|---:|---:|
| Frontend | 18,000 | 3,368 |
| Backend | 18,000 | 5,385 |
| AI/ML engine | 15,000 | 2,350 |
| Data engineering | 10,000 | 772 |
| Price intelligence | 10,000 | 0 |
| User and admin systems | 8,000 | 0 |
| Tests and automation | 9,000 | 2,121 |
| Infrastructure | 5,000 | 590 |
| Documentation and tooling | 7,000 | 554 |
| **TOTAL** | **100,000** | **15,140** |

*Measured on `main` after PR #40 (`129ec0f`) across 233 tracked files via `python scripts/count_loc.py`.*
