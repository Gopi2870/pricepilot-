# Lines of Code (LOC) Report

This report tracks meaningful, non-blank lines of code across PricePilot, measured by `scripts/count_loc.py`.

Excluded directories and files: `node_modules`, `.venv`, `dist`, `build`, `coverage`, lockfiles, and generated artifacts.

| Component | Target LOC | Current LOC |
|---|---:|---:|
| Frontend | 18,000 | 3,396 |
| Backend | 18,000 | 6,824 |
| AI/ML engine | 15,000 | 4,225 |
| Data engineering | 10,000 | 772 |
| Price intelligence | 10,000 | 0 |
| User and admin systems | 8,000 | 0 |
| Tests and automation | 9,000 | 3,552 |
| Infrastructure | 5,000 | 590 |
| Documentation and tooling | 7,000 | 632 |
| **TOTAL** | **100,000** | **19,991** |

*Measured on `main` after PR #70 (`1ae06c2`) across 299 tracked files via `python scripts/count_loc.py`.*
