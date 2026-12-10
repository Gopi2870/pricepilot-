# Lines of Code (LOC) Report

This report tracks meaningful, non-blank lines of code across PricePilot, measured by `scripts/count_loc.py`.

Excluded directories and files: `node_modules`, `.venv`, `dist`, `build`, `coverage`, lockfiles, and generated artifacts.

| Component | Target LOC | Current LOC |
|---|---:|---:|
| Frontend | 18,000 | 3,396 |
| Backend | 18,000 | 5,636 |
| AI/ML engine | 15,000 | 4,225 |
| Data engineering | 10,000 | 772 |
| Price intelligence | 10,000 | 0 |
| User and admin systems | 8,000 | 0 |
| Tests and automation | 9,000 | 3,064 |
| Infrastructure | 5,000 | 590 |
| Documentation and tooling | 7,000 | 606 |
| **TOTAL** | **100,000** | **18,289** |

*Measured on `main` after PR #60 (`5b10188`) across 276 tracked files via `python scripts/count_loc.py`.*
