# Notebooks

Notebooks show how every number in the README, `docs/` and the public page was obtained. Anyone can rerun them and get the same results.

## How to run

```bash
make data        # once: download the CFPB archive (1.4 GB) and convert it to Parquet
make notebooks   # run every notebook top to bottom and save its outputs
```

A notebook is done only when `make notebooks` runs it without errors. CI cannot run them (they need the full dataset), so run them locally before opening a pull request, and commit them with their outputs so GitHub shows the tables and charts.

## Notebooks

| Notebook | Phase | Content |
|---|---|---|
| [`01_data_inspection`](01_data_inspection.ipynb) | 1 | Columns, labels, time coverage, duplicates and redaction of the CFPB archive |
| `02_baseline` | 2 | TF-IDF + logistic regression on the date split (planned) |
| `03_encoder` | 2 | Fine-tuned BERT-style encoder (planned) |
| `04_llm_comparison` | 2 | Local and Bedrock LLMs, LoRA, extraction results (planned) |
| `05_calibration_thresholds` | 2 | ECE, Brier, temperature scaling and the human review threshold (planned) |
| `06_error_analysis` | 2 | Error analysis and model card inputs (planned) |
| `07_retrieval_eval` | 3 | Retrieval precision@k and personal data detection (planned) |

## What goes in a notebook

- Exploration and results: data inspection, data quality, model comparisons, calibration, error analysis. Infrastructure work needs no notebook.
- **No training in notebooks.** Training runs are scripts in `src/` that log to MLflow; notebooks read those results and plot them.
- Workflow: prototype in the notebook; once it works, move reusable logic to `src/` (with tests) and import it back.

## Format

1. **Header:** title, date, author (Luis Renteria Lezano). No AI attribution.
2. **Executive summary:** goal, data source with link, task or target, and 3-5 key findings with their headline numbers and links to their sections.
3. **Reproducibility & setup:** one code cell with imports from `src/`, paths, seed and display settings.
4. **Numbered sections from basic to important:** schema and types, what each column means, missing values and duplicates, label distribution, time coverage, then the specific findings.
5. After each analysis, a short markdown cell with **Insight** (what the result shows) and **Action** (what we do because of it). Cite the ADR if there is one; otherwise give the reason in one line.
6. **Conclusions & next steps** at the end, with a link to the next notebook.

## Readability

- Readable in about 10 minutes: 20-30 short cells, one chart per finding, `head()` or top-N instead of big tables, no giant outputs.
- Charts: colorblind-safe palette (never red vs green), a clear title, axis labels with units. Figures used by the README or the public page are saved to `assets/figures/` at moderate dpi, to keep files small.

## Computation

- DuckDB (SQL over the Parquet files in `data/processed/`) for anything on the full dataset (17.5 M rows with long texts). pandas only for small result tables and plots, because pandas loads everything into memory.
- Queries live in `src/fintriage/data/queries.py`, so the notebooks and the public page script use the same code and the numbers match.

## Privacy and ethics

- Never print narratives in bulk: at most 1-3 short examples, and only redacted text windows.
- Leaked personal data (emails, phone numbers) is only counted, never printed.
- Never show rankings of companies by number of complaints. Narratives are unverified allegations.
