# ADR 0001: Repository layout

- Status: accepted
- Date: 2026-12-12

## Context

FinTriage has several parts: a data pipeline, a model lab, an API and agent, Kubernetes manifests, Terraform for AWS, and a public demo. One person builds it. Every stage must be reproducible with one command, and CI must check every change.

## Decision

One repository (a monorepo) with this layout. Folders are created only when a phase needs them.

```
fintriage/
├── src/fintriage/    # Python package: shared code for data, lab, API and agent
├── tests/            # pytest tests, one module per source module
├── notebooks/        # NN_short_name.ipynb: analysis and results, committed with outputs
├── assets/figures/   # charts used by the README and the public page
├── data/             # raw/ (ZIPs) and processed/ (Parquet); gitignored, rebuilt by `make data`
├── dbt/              # dbt staging and marts (Phase 1)
├── infra/
│   ├── core/         # Terraform: always on (data bucket, budgets, queues, public demo); never destroyed
│   └── platform/     # Terraform: VPC, EKS, RDS; destroyed after each session
├── deploy/           # kind config and Helm charts (Phase 4)
├── docs/
│   ├── roadmap.md
│   └── adr/          # architecture decision records
├── Makefile          # one-command shortcuts: make data, make notebooks, make test
├── pyproject.toml    # package metadata, dependencies, ruff and pytest config
├── uv.lock           # exact version of every dependency, managed by uv
└── .python-version   # Python 3.12, read by uv
```

- Python code uses the `src/` layout: tests import the installed package, not files that happen to sit in the working folder.
- The two Terraform folders have separate state, so destroying the platform never touches the core stack.
- Dependencies are managed with uv. `uv.lock` pins the exact version of every package, so `uv sync` rebuilds the same environment on any machine and in CI. (Changed on 2026-12-13: the first version used conda, which has no lockfile in this setup.)
- Notebooks show how every published number was obtained; reusable logic lives in `src/` and the notebooks import it. (Added on 2026-12-13, with `assets/`, `data/` and the `Makefile`.)

## Alternatives

- **One repository per service:** cleaner boundaries, but shared code and models would need versioned packages, and one-command reproducibility would span several repositories. Too much overhead for one person.
- **Flat layout (package at the root):** simpler, but tests can pass by importing local files that are not part of the installed package.

## Consequences

- One CI pipeline checks everything. When the repository grows, CI jobs will use path filters so a docs change does not run the model tests.
- A recruiter sees the whole system in one place.
