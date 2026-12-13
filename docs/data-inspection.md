# CFPB narratives archive: inspection results

Inspected on 2026-12-13, before writing any loader. Source: the 21 ZIP files listed on the [CFPB narratives archive page](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/) (all published 2026-09-14).

## Files

- 21 ZIP files, 1.4 GB compressed in total. File names follow `CCDB_Export_<n>_<period>.zip` and live under `https://files.consumerfinance.gov/f/documents/`.
- Each ZIP holds one UTF-8 CSV with a header row. The CSVs are large once unzipped (the Aug 2026 file alone is 177 MB), so loaders must stream them instead of loading a file into memory.
- The archive page has no data dictionary and no notes on redaction.

## Columns

All 21 files have the same 16 columns, in this order:

| Column | Notes |
|---|---|
| `Date received` | ISO date (`YYYY-MM-DD`), never empty. Used for the date split. |
| `Product` | Never empty. Model target. Labels changed twice (see below). |
| `Sub-product` | Often empty in old rows (23% before May 2018). |
| `Issue` | Never empty. Model target. 165 distinct values before May 2018, 84 in Aug 2026. |
| `Sub-issue` | Often empty in old rows (48% before May 2018). |
| `Consumer complaint narrative` | The text. Empty in most rows (see below). |
| `Company public response` | Optional public statement chosen by the company. Mostly empty. Not a model input. |
| `Company` | Company name. Never a model input. |
| `State` | US state code. |
| `ZIP code` | Mostly 5 digits; some partly (`123XX`) or fully (`XXXXX`) redacted. |
| `Tags` | `Older American`, `Servicemember`, both, or empty. |
| `Submitted via` | Web, Referral, Phone, Postal mail, Fax, Email. |
| `Date sent to company` | ISO date. |
| `Company response to consumer` | How the company closed the complaint. Outcome target. |
| `Timely response?` | Yes or No. |
| `Complaint ID` | Unique across all 21 files (17,533,918 IDs, no duplicates). Primary key. |

## Findings

- **Volume:** 17.5 M complaints in total; only 3.85 M (22%) have a narrative.
- **Narrative date range:** no narratives before Mar 2015 (the CFPB began publishing them then). From Mar 2015 to Aug 2025, 25-50% of complaints per month have one. The share then falls: 15% in late 2025, about 3% in 2026, and a single narrative in Aug 2026. Usable narratives therefore run from Mar 2015 to Jul 2026.
- **Outcome column exists:** `Company response to consumer` is present and final for narrative rows (about 100 of 3.85 M are `In progress`). Old labels (`Closed`, `Closed with relief`, `Closed without relief`) appear only up to 2017 and need mapping. `Untimely response` describes timing, not an outcome.
- **Outcome drift:** among narrative rows, `Closed with non-monetary relief` rises from about 10% (2015-2021) to 44% (2024), then falls to 12% (2026).
- **Two label changes:**
  - Apr 21-24, 2017: new product names (for example, `Credit reporting` became `Credit reporting, credit repair services, or other personal consumer reports`; `Bank account or service` became `Checking or savings account`; `Credit card` and `Prepaid card` merged).
  - Aug 17-25, 2023: renamed again (for example, `Credit reporting or other personal consumer reports`); `Credit card` and `Prepaid card` split again; new `Debt or credit management`.
- **Product mix shift in 2026:** credit reporting has 913 K narratives in 2025 but only 5 K in 2026. The most recent months look very different from training data.
- **Exact duplicate narratives:** 43% of narrative rows in the Aug-Oct 2024 file repeat another row's text word for word (7% in Apr 2026).
- **Redaction:** names, account numbers and most other details appear as `XXXX`. Dates appear as `XX/XX/XXXX` (sometimes with the year kept, as `XX/XX/2024`). Dollar amounts are kept, written as `{$1000.00}`. A few unredacted emails and phone numbers slip through (under 0.01%).

## What this changes

- Outcome prediction is possible: the column exists.
- Date extraction can only recover a year, when one is left. Amount extraction works on the `{$...}` format.
- Loaders keep only rows with a narrative for the model data. Counts for the stats page can use all rows.
- Deduplication must run before the date split. Otherwise the same text can land in both train and eval, and scores look better than they are.
- Label normalization (separate ADR) must handle the 2017 and 2023 changes.
- Open question for Phase 2: the eval set from 2026 has a very different product mix. Decide whether to evaluate on 2026, on late 2025, or on both.
