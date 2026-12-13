# FinTriage

FinTriage is a work-in-progress AI system that triages financial customer complaints. This README lists only what is already built. The plan, phases and target metrics are in [docs/roadmap.md](docs/roadmap.md).

**Status:** Phase 1 (data) in progress. Nothing user-facing yet.

## What works today

- Python 3.12 package skeleton with pytest, managed with uv (exact versions locked in `uv.lock`).
- Pre-commit checks on every commit: ruff (lint and format), gitleaks (secret scanning), lockfile check and a large-file guard.
- CI on GitHub Actions runs the same checks plus the tests on every pull request. `main` accepts changes only through pull requests with green CI.
- Data download and conversion: `make data` downloads the 21 ZIP files of the public CFPB narratives archive (1.4 GB) and converts them once to Parquet, checking that every file has the expected columns.
- Data inspection notebook: [`notebooks/01_data_inspection.ipynb`](notebooks/01_data_inspection.ipynb) computes every number below with DuckDB queries from [`src/fintriage/data/queries.py`](src/fintriage/data/queries.py).

## Key data findings

Narratives are unverified allegations by consumers; FinTriage never ranks companies.

- **Only 22% of the 17.5 M complaints have a narrative**, and the share falls to 2.5% in 2026. ([notebook section 5](notebooks/01_data_inspection.ipynb#5.-Narrative-coverage-over-time))
- **Product labels were renamed in Apr 2017 and Aug 2023**, so v1 trains only on the stable period since Aug 26, 2023. ([section 7](notebooks/01_data_inspection.ipynb#7.-Product-label-changes))
- **Up to 55% of a month's narratives are exact copies** of another one, so duplicates are removed before the date split. ([section 9](notebooks/01_data_inspection.ipynb#9.-Duplicate-narratives))

![Share of complaints with a narrative, by year](assets/figures/narrative_share_by_year.png)

All findings: [docs/data-inspection.md](docs/data-inspection.md).

## Development

```bash
uv sync
uv run pre-commit install
make test
make data        # download and convert the CFPB archive (1.4 GB)
make notebooks   # rerun the notebooks
```

## License

MIT
