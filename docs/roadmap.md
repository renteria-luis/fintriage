# FinTriage roadmap

This is the plan. The README lists only what is already built.

## The problem

Every company with customers receives complaints. Someone has to read each one, decide what it is about, send it to the right team, judge how urgent it is and reply. Misrouted tickets waste time and money. In regulated sectors such as banking and insurance, they also create legal risk.

## What FinTriage will do

For each complaint, FinTriage will:

1. Predict the product and the issue, which decide the team it goes to.
2. Predict the likely outcome: how the company is likely to close the complaint (for example, "closed with explanation" or "closed with monetary relief").
3. Extract key fields as JSON (amount, account type, and the year when the date is not fully redacted).
4. Score urgency and detect personal data. Tickets with personal data are processed only by local models.
5. Retrieve similar past complaints and draft a suggested reply for the support agent, with those cases shown as evidence (RAG). The draft is an extra, not the main output.
6. Send low-confidence cases to a human review queue. Reviewer corrections become new training data.

## The question it answers

For this task, should a company use a local model (free and private), a paid API model, or a small fine-tuned model? How accurate is each one, and what does it cost per 1,000 tickets?

## Success metrics

- Routing quality: macro-F1 for product and issue, measured on complaints newer than the training data.
- Outcome prediction: macro-F1 (most complaints close "with explanation", so accuracy would be misleading).
- Extraction: share of answers with valid JSON, and accuracy per field.
- Calibration: ECE and Brier score, before and after temperature scaling.
- Automation rate: share of tickets routed without human review, at a fixed precision.
- Personal data: recall and precision on synthetic personal data.
- Latency: p50 and p95 per ticket.
- Cost: US$ per 1,000 tickets, for each model.
- Retrieval quality: precision@k for similar past cases.
- Demo cost: the always-on public demo costs under US$1/month.

Targets are set after the Phase 2 baseline.

## Architecture

1. **Model lab (laptop):** model comparisons, fine-tuning and evaluation, tracked in MLflow.
2. **Platform (Kubernetes):** API, agent, database, RAG, review queue and monitoring. Runs locally on kind, and on Amazon EKS only during demo sessions. A replay script sends archived complaints in date order to an Amazon SQS queue to simulate tickets arriving.
3. **Public demo (always on, near-free):** static page on S3 + CloudFront, and AWS Lambda running the fine-tuned encoder (ONNX, INT8) on CPU plus one low-cost Bedrock model with a daily cap. Answers from the other models are precomputed for sample tickets.

## Planned stack

- **ML:** PyTorch, Hugging Face, scikit-learn, LoRA, ONNX Runtime, Ollama, Amazon Bedrock, MLflow
- **Data:** PostgreSQL + pgvector, dbt, Pydantic, DuckDB + Parquet (analysis), Jupyter
- **Apps and agents:** FastAPI, LangGraph, MCP
- **Infrastructure:** Docker, Kubernetes (kind, EKS), Helm, Terraform, AWS (Lambda, S3, CloudFront, DynamoDB, SQS, RDS), GitHub Actions with OIDC
- **Observability:** Prometheus, Grafana, Langfuse / OpenTelemetry, k6 / Locust

## Data

Complaint narratives come from the public [CFPB Consumer Complaint Database narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/), covering complaints from Dec 2011 to Aug 2026; narratives exist only from Mar 2015 to Jul 2026 (inspection results in `docs/data-inspection.md` and `notebooks/01_data_inspection.ipynb`). The CFPB stopped publishing new narratives in Aug 2026, so FinTriage simulates a live stream by replaying archived complaints in date order.

Narratives are unverified allegations by consumers. FinTriage routes tickets; it does not rank or judge companies. This project is not affiliated with the CFPB.

## Schedule

- Each phase ends with something that works and can be shown.
- Phases run in order: do not start a phase before the previous one is done, unless Luis agrees.
- No Kubernetes, agent or RAG work until the Phase 2 comparison table has real numbers.
- End dates are targets, not deadlines. Review them at the end of each phase.

| Phase | Length | Target end |
|---|---|---|
| 0. Setup | 3-4 days | Dec 18, 2026 (done Dec 12) |
| 1. Data | 2 weeks | Jan 1, 2027 |
| 2. Model lab | 3 weeks | Jan 22, 2027 |
| 2.5. Public demo v1 | 3-4 days | Jan 27, 2027 |
| 3. API, agent, RAG, MCP | 3 weeks | Feb 17, 2027 |
| 4. Kubernetes | 2 weeks | Mar 3, 2027 |
| 5. AWS platform | 2 weeks | Mar 17, 2027 |
| 6. Observability | 2 weeks | Mar 31, 2027 |
| 7. Wrap-up | 1 week | Apr 7, 2027 |

## Phase 0: Setup (done)

- Built: public repo `fintriage`; repo layout in `docs/adr/0001-repo-layout.md`; GitHub Projects board with weekly sprints; pre-commit with secret scanning and ruff; CI; branch protection on `main`; AWS Budgets alerts.

## Phase 1: Data (2 weeks)

- Source: CFPB narratives archive. It covers complaints received from Dec 1, 2011 to Aug 14, 2026, in ZIP files split by period.
- Inspect the files and confirm the real columns (done: `notebooks/01_data_inspection.ipynb`, summary in `docs/data-inspection.md`; the company response column exists).
- Local data (done): `make data` downloads the 21 ZIPs and converts them once to Parquet; notebooks query the Parquet files with DuckDB.
- Build: upload the raw ZIPs to S3 and load a local PostgreSQL in Docker; clean, dedupe and validate with Pydantic, saving rejected rows with reason codes; dbt staging and marts with tests.
- Labels: product and issue names changed on Apr 21-24, 2017 and Aug 17-25, 2023. v1 keeps only the stable period, from Aug 26, 2023. Mapping older names to the current ones is a Phase 2 experiment.
- Stats page: version 1 of the "Data" tab (Phase 2.5): 2-3 static charts from notebook 01, no filters, made by the same script, published on S3 + CloudFront (no company rankings). This is the first public link. Its Terraform goes in the `infra/core` stack.
- Done when: one command rebuilds the database from scratch, all dbt tests pass, `make notebooks` runs notebook 01, and the stats page URL is live.

## Phase 2: Model lab (3 weeks)

- Split by date: train on older complaints and evaluate on the most recent ones. This is more realistic than a random split, because the model always predicts the future.
- Open question from Phase 1: the product mix changes in 2026 (credit reporting narratives drop from 913 K in 2025 to 5 K). Decide whether the eval set comes from 2026, late 2025 or both, and report metrics per period.
- Eval set: 2,000 held-out complaints from the most recent period, plus 200 that Luis reviews by hand. On the 200, Luis also labels urgency (with a written rubric) and the key fields, because the data has no labels for them.
- Targets: product and issue; company response. Training data uses the stable label period (since Aug 26, 2023), with exact duplicate narratives removed before the split. Experiment: map older label names to the current ones; adopt it (and write the ADR) only if more years of training data improve macro-F1. The company name is never a model input: in the real use case one company triages its own tickets, and the model must not learn per-company behavior.
- Models: TF-IDF + logistic regression baseline; 3-4 local LLMs with Ollama (Llama, Qwen, Gemma and Mistral families); 2 low-cost Bedrock models in batch mode (if possible, one model family both locally and on Bedrock); full fine-tune (all layers) of a BERT-style encoder with PyTorch + Hugging Face; LoRA on a small LLM that outputs the full JSON. Track every run in MLflow.
- Extraction: share of answers with valid JSON, and accuracy per field (amount, account type, year) on the 200.
- Calibration: ECE and Brier score for every model; temperature scaling fitted on a separate calibration slice, never on the eval set. LLMs give no reliable probability, so their confidence is the agreement rate across several sampled answers.
- Reproducibility: pin exact model versions (Ollama tag and digest, Hugging Face commit, versioned Bedrock model ID) and random seeds; every run that calls a paid API takes `--max-budget-usd` and aborts before going over it; a golden dataset of 50-100 fixed cases.
- Done when: a public report shows a comparison table (macro-F1, ECE, p50/p95 latency, cost per 1,000 tickets, memory), extraction and urgency results on the 200, error analysis and a model card, and one command reproduces the results.

## Phase 2.5: Public demo v1 (3-4 days)

- Build (Terraform, `infra/core` stack): export the fine-tuned encoder to ONNX with INT8 weights and measure the accuracy lost in the conversion. AWS Lambda runs it on CPU, as a zip package if it fits in 250 MB, otherwise as a container image in private ECR.
- The LoRA LLM is too heavy for Lambda: its answers, and the local-model answers, are precomputed for sample tickets. One low-cost Bedrock model answers live, with a daily cap. A model selector shows each model's answer to the same ticket.
- All budget guardrails in `AGENTS.md` exist before the Bedrock call goes public.
- "Data" tab, built after the live demo works: 4-6 static, precomputed charts (for example: share of complaints with a narrative by year, product renames, duplicate narratives, company response outcomes, product mix 2025 vs 2026), each with one line of explanation and a link to its notebook section; small summary tables (counts by year and product) as small JSON or Parquet files on S3, with 1-2 filters (year, product) in the browser. A script that reuses `src/fintriage/data/queries.py` generates everything, never by hand, so the numbers match the notebooks. Cost: US$0 extra (static files on S3 + CloudFront). Out of scope: live queries over the 17.5 M rows and company rankings.
- Done when: the public demo URL classifies a pasted ticket, and its expected cost is under US$1/month.

## Phase 3: API, agent, RAG, MCP (3 weeks)

- Build: FastAPI REST API; embeddings in PostgreSQL + pgvector with a retrieval eval (precision@k); LangGraph agent (classify → predict outcome → retrieve → draft → confidence check → human review); MCP server with tools to search complaints, classify a ticket, get stats and find similar cases; review queue whose corrections become training data; prompt-injection tests.
- Retrieval only uses complaints dated before the ticket being processed. Otherwise the system "sees the future" and the evaluation is invalid.
- Confidence check: the human review threshold uses calibrated confidence from Phase 2.
- Personal data: detection is measured with synthetic personal data injected into sample narratives (recall and precision). Personal data is masked before it reaches logs, traces or the vector store, so one customer's data can never show up as another customer's "similar case". Tickets with personal data go only to local models.
- Draft reply: agent assist for the support agent; it never sends anything to the consumer. Compliance tests with trap tickets check that the draft does not promise refunds, admit fault or invent policies. Draft quality is rated on the 200 with a short rubric (an LLM judge is allowed only if it is checked against Luis's ratings).
- CI: pytest, plus the golden dataset for the models that run on GitHub's servers (baseline and encoder). LLM golden runs are manual, with `--max-budget-usd`.
- Done when: the whole system runs end to end with docker compose, and CI fails if quality drops.

## Phase 4: Kubernetes (2 weeks)

- Build: one container per service; kind cluster; Helm charts; health checks; autoscaling.
- Ticket stream: a replay script sends archived complaints in date order to an SQS queue; a worker reads the queue and runs the pipeline; tickets that fail several times go to a dead-letter queue.
- Retraining: a Kubernetes Job retrains and evaluates the model when enough review corrections accumulate.
- Done when: one command starts everything on kind and replayed tickets flow from SQS through the system.

## Phase 5: AWS platform (2 weeks, target before Mar 22, 2027)

- Build (Terraform, `infra/platform` stack, separate state from `infra/core`): VPC (no NAT Gateway), EKS, RDS PostgreSQL + pgvector, least-privilege IAM (including the worker's permission to read the SQS queue) and SSM Parameter Store or Secrets Manager; GitHub Actions CI/CD with OIDC (no stored AWS keys) for both stacks; a nightly workflow that destroys the platform stack if it is still up.
- EKS runs only in on-demand sessions: the deploy workflow is started by hand once the cluster exists. At least one session is recorded for the portfolio.
- Done when: `terraform apply` and deploy work from CI, and `terraform destroy` on the platform stack leaves the core stack untouched and the demo live.

## Phase 6: Observability (2 weeks)

- Build: Prometheus + Grafana (latency, errors, cost per ticket, review queue size, accuracy over time); drift alert; LLM tracing with self-hosted Langfuse or OpenTelemetry; runbook; a simulated incident with a postmortem; load test with k6 or Locust (never against the public Bedrock demo); system design doc with diagram and ADRs.
- Done when: dashboards, postmortem and design doc are in the repo.

## Phase 7: Wrap-up (1 week)

- Build: a 3-minute demo video; an article with the lab results.
- Done when: video and article are published.

## The project is done when

- The public GitHub repo has a README, architecture diagram, ADRs and the lab report.
- The live demo URL costs under US$1/month.
- Each stage is reproducible with one command.
- The 3-minute video, the article and the resume bullets with real numbers are ready.
