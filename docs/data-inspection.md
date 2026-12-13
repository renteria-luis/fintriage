# CFPB narratives archive: inspection summary

Inspected on 2026-12-13, before writing any loader. Every number below comes from [`notebooks/01_data_inspection.ipynb`](../notebooks/01_data_inspection.ipynb); each line links to its section. Source: the 21 ZIP files on the [CFPB narratives archive page](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/). Rerun with `make data` and `make notebooks`.

## Findings

- **Files and columns** ([section 2](../notebooks/01_data_inspection.ipynb#2.-Files-and-schema)): 21 ZIP files, 1.4 GB compressed and 9.3 GB as CSV. All share the same 16 columns.
- **Volume** ([section 4](../notebooks/01_data_inspection.ipynb#4.-Missing-values-and-duplicate-IDs)): 17,533,918 complaints, each with a unique `Complaint ID`. Only 3.85 M (22%) have a narrative.
- **Narrative dates** ([section 5](../notebooks/01_data_inspection.ipynb#5.-Narrative-coverage-over-time)): no narratives before Mar 19, 2015. The share of complaints with text peaks at 47.5% in 2017, then falls to 22.5% in 2025 and 2.5% in 2026; Aug 2026 has a single narrative.
- **Outcome column** ([section 6](../notebooks/01_data_inspection.ipynb#6.-Labels-and-outcomes)): `Company response to consumer` exists and is final for narrative rows (114 are "In progress"). Old labels stop by Apr 2017. "Non-monetary relief" drifts from 7-14% of narratives (2015-2021) to 44% (2024) and 12% (2026).
- **Label changes** ([section 7](../notebooks/01_data_inspection.ipynb#7.-Product-label-changes)): products were renamed on Apr 21-24, 2017 and Aug 17-25, 2023. Labels are stable since Aug 26, 2023.
- **Product mix** ([section 8](../notebooks/01_data_inspection.ipynb#8.-Product-mix:-2025-vs-2026)): credit reporting has 912,756 narratives in 2025 (75% of the year) and 4,945 in 2026 (4%).
- **Duplicates** ([section 9](../notebooks/01_data_inspection.ipynb#9.-Duplicate-narratives)): 43% of narratives in Aug-Oct 2024 repeat another one's exact text (7% in Apr 2026). Within single months the share peaks at 55% (Apr 2025).
- **Redaction** ([section 10](../notebooks/01_data_inspection.ipynb#10.-Redaction)): 70% of narratives contain `XXXX` masks; 25% contain masked dates (`XX/XX/XXXX`) and 8% keep the year; 22% contain dollar amounts, written as `{$1000.00}`. 341 look like unmasked emails and 22 like phone numbers (counted, never printed).

## What this changes

- Outcome prediction is a third target.
- Extraction targets: amount, account type, and the year when it is not masked.
- Model data uses only rows with a narrative, from the stable label period (since Aug 26, 2023). Counts for the stats page use all rows.
- Exact duplicates are removed before the date split, so the same text never lands in both train and eval.
- Open question for Phase 2: whether the eval set comes from 2026 (very different product mix), late 2025, or both.

## Corrections to the first version (2026-12-13)

- 2026 narrative share: 2.5% for the whole year (the first version said "about 3%").
- Unmasked emails: 341 narratives (0.009%) once already-masked addresses such as `XXXX@XXXX.com` are excluded; the first version said "under 0.01%" from two files only.
