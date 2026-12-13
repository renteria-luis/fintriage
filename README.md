# FinTriage

FinTriage is a work-in-progress AI system that triages financial customer complaints. This README lists only what is already built. The plan, phases and target metrics are in [docs/roadmap.md](docs/roadmap.md).

**Status:** Phase 1 (data) starting. Nothing user-facing yet.

## What works today

- Python 3.12 package skeleton with pytest, managed with uv (exact versions locked in `uv.lock`).
- Pre-commit checks on every commit: ruff (lint and format), gitleaks (secret scanning), lockfile check and a large-file guard.
- CI on GitHub Actions runs the same checks plus the tests on every pull request. `main` accepts changes only through pull requests with green CI.

## Development

```bash
uv sync
uv run pre-commit install
uv run pytest
```

## License

MIT
