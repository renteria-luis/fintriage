# FinTriage: rules for coding agents

FinTriage is a portfolio project: a complete, measured, production-style AI system that triages financial complaints.

- What is built today: `README.md`. It lists only what exists in the repo; plans go in `docs/roadmap.md`.
- The plan (problem, target metrics, architecture, phases and done criteria): `docs/roadmap.md`.
- Private rules for working with Luis, the project owner: `AGENTS.local.md` (not in the repo). If it exists, read it too. Where the two files conflict, `AGENTS.local.md` wins.
- Work one phase at a time. Do not start a phase before the previous one is done, unless Luis agrees.
- No Kubernetes, agent or RAG work until the Phase 2 comparison table has real numbers.

## 1. Data rules

- Use only public data from the CFPB narratives archive (link in `docs/roadmap.md`). Never use non-public data.
- Inspect the files and confirm the real columns before writing loaders.
- Narratives are unverified allegations. Never publish company rankings or judgments as facts, including on the stats page and in the demo.
- No new data collection, and no personal data beyond what the CFPB already redacted.

## 2. Budget rules (hard limits)

- Out-of-pocket cost: US$5/month maximum. Target under US$1/month for the always-on demo.
- The AWS account runs on limited credits (details in `AGENTS.local.md`).
- Region: us-east-1 only. If a Bedrock model fails on the Free plan (for example, because it needs cross-Region inference), pick another model.
- Hourly-billed resources (EKS, EC2, RDS, load balancers) exist only during sessions.
- No NAT Gateway. Do not "stop" RDS to save money (AWS restarts it after 7 days): destroy it with a final snapshot.
- Always-on parts use only Lambda, S3, CloudFront, DynamoDB and SQS (all near US$0 when idle), plus one private ECR repository only if the Lambda model does not fit in a zip package (Lambda cannot pull images from ECR Public). EKS images go to ECR Public or GitHub Container Registry.
- Two Terraform stacks with separate state: `infra/core` (always on: data bucket, budgets, queues and the public demo) and `infra/platform` (VPC, EKS, RDS; destroyed after each session). Destroying the platform must never touch the core stack.
- Ticket stream: Amazon SQS with a dead-letter queue (the free tier covers 1M requests per month). No Kafka and no Amazon MSK.
- Never create an AWS Organization or Control Tower: it upgrades the account to Paid and the credits expire immediately.
- Guardrails: a US$3 monthly cost budget with credits excluded and alerts at US$1, US$2 and US$3; a budget action that removes the demo's Bedrock permission at US$4, filtered to Bedrock costs so credit-paid EKS sessions do not trigger it; Lambda reserved concurrency; a daily call cap stored in DynamoDB; CloudWatch log retention of 7 days. All of them exist before any Bedrock call goes public.
- Bedrock: small low-cost models; batch mode for evals; expensive models only on 500 samples or fewer.
- Before creating anything billable, state the expected cost and wait for Luis's OK.

## 3. Engineering rules

- Write all code, comments, docs and commit messages in English.
- Python 3.12 managed with uv (`uv.lock` is committed; add packages with `uv add`); ruff; type hints; single quotes; small functions (prefer functions over classes unless a class clearly helps).
- Every module gets pytest tests. Keep CI green.
- In Terraform files, add short comments that explain why each resource exists.
- Record important decisions as ADRs in `docs/adr/` (context, decision, alternatives, consequences).
- Never commit secrets: use `.env` (gitignored) and secret scanning in pre-commit.
- Ask before deleting data or doing anything hard to undo.
- Keep the UI minimal and functional. No visual polish.
- Check GPU memory with `nvidia-smi` before choosing model sizes; if it is not enough, use smaller models or free Kaggle/Colab GPUs.
- At the end of each phase, update `README.md` (status and results).
- Every number in `README.md`, `docs/` or the public page comes from a notebook cell or a script output that anyone can rerun. Never from unsaved terminal commands.
- Notebooks (`notebooks/NN_short_name.ipynb`) explore data and show results; they never train models (training runs are scripts in `src/` that log to MLflow). Format and rules: `notebooks/README.md`.
- Heavy queries on the full dataset use DuckDB over the Parquet files in `data/processed/`; pandas only holds small results.
- A notebook is done only when `make notebooks` runs it top to bottom. Commit it with its outputs.

## 4. Evaluation and safety rules

- Split by date. Retrieval (RAG) only uses complaints dated before the ticket being processed.
- Pin exact model versions (Ollama tag and digest, Hugging Face commit, versioned Bedrock model ID) and random seeds, and log them in MLflow.
- Every run that calls a paid API takes `--max-budget-usd` and aborts before going over it.
- The company name is never a model input.
- Calibrate confidence before using it for the human review threshold.
- Mask personal data before it reaches logs, traces or the vector store.
- A golden dataset (50-100 fixed cases) runs in CI for the models that fit there (baseline and encoder).

## 5. Git workflow

- Every change goes through a short-lived branch and a pull request into `main`. CI must pass before merging. Never push directly to `main`.
- Squash merge: each pull request becomes one commit on `main`.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `ci:`, `build:`, `chore:`): one short subject line in the imperative, 72 characters at most, no body.
- Pull request titles use the same format. Pull request descriptions: 1-3 short bullets.

## 6. Out of scope

- Not a commercial product.
- No company rankings or judgments.
- No UI polish.
