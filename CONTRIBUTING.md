# Contributing to PricePilot

Thank you for contributing to PricePilot. We follow a structured, quality-first engineering workflow across all modules.

## Branching & Pull Request Workflow

1. Create a feature branch from `main` using a descriptive prefix:
   - `feature/<module-or-capability>`
   - `fix/<issue-summary>`
   - `chore/<infra-or-tooling>`
   - `docs/<documentation-area>`
2. Keep commits focused, atomic, and meaningful.
3. Ensure all relevant unit and integration tests pass locally before opening a Pull Request.
4. Every Pull Request must document:
   - **Objective**: What problem or feature is addressed.
   - **Implementation Details**: Key architectural and code changes.
   - **Files Changed**: Summary of added/modified modules.
   - **Tests Performed**: Exact commands run and observed results.
   - **Known Limitations**: Any remaining gaps or follow-up items.
5. Do not merge a Pull Request until CI checks pass.

## Code Quality Standards

- **Backend (Python)**: Type hints everywhere, Pydantic v2 schemas, async SQLAlchemy 2.0 patterns, Ruff formatting/linting, and Pytest coverage.
- **Frontend (TypeScript/React)**: Strict TypeScript (`tsc --noEmit`), accessible semantic HTML, responsive Tailwind CSS, and Vitest + Testing Library tests.
- **Copy & UX**: Write clear, natural, human-centered microcopy. Avoid robotic boilerplate or exaggerated marketing hype.
- **Data Integrity**: Never fabricate real-world prices or reviews. Use provider adapters and clearly label simulated development data.
