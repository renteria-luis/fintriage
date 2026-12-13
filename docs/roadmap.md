# FinTriage roadmap

Each phase ends with something that works and can be shown. Phases run in order: do not start a phase before the previous one is done, unless Luis agrees.

## Schedule

- End dates are targets, not deadlines. Review them at the end of each phase.
- If the schedule slips, cut Kafka first: keep Airflow and replay tickets with a small script that calls the API.

| Phase | Length | Target end |
|---|---|---|
| 0. Setup | 3-4 days | Dec 18, 2026 |
| 1. Data | 2 weeks | Jan 1, 2027 |
| 2. Model lab | 3 weeks | Jan 22, 2027 |
| 2.5. Public demo v1 | 3-4 days | Jan 27, 2027 |
| 3. API, agent, RAG, MCP | 3 weeks | Feb 17, 2027 |
| 4. Kubernetes | 2 weeks | Mar 3, 2027 |
| 5. AWS platform | 2 weeks | Mar 17, 2027 |
| 6. Observability | 2 weeks | Mar 31, 2027 |
| 7. Wrap-up | 1 week | Apr 7, 2027 |

## Phase 0: Setup (3-4 days)

- Build: public repo `fintriage`; repo layout recorded in `docs/adr/0001-repo-layout.md`; review the success metrics in the README; GitHub Projects board with weekly sprints; pre-commit with secret scanning and ruff; CI skeleton; branch protection on `main` (changes only through pull requests, and CI must pass); AWS Budgets alerts.
- Done when: CI is green and the budget alerts exist.

## Phase 1: Data (2 weeks)

- Source: CFPB narratives archive (link in the README). It covers complaints received from Dec 1, 2011 to Aug 14, 2026, in ZIP files split by period. Each complaint should include the consumer's text and labels such as product, issue and company.
- Build: download the archive to S3 (compressed raw files) and to a local PostgreSQL in Docker; clean, dedupe and validate with Pydantic, saving rejected rows with reason codes; dbt staging and marts with tests.
- Label normalization: product and issue names changed over the years (for example, in 2017). Map them to one taxonomy, or keep only a period with stable labels. Record the choice in an ADR.
- Stats page: counts by product, issue and month (no company rankings), published as a static page on S3 + CloudFront. This is the first public link. Its Terraform goes in the `infra/demo` stack.
- Done when: one command rebuilds the database from scratch, all dbt tests pass, and the stats page URL is live.

## Phase 2: Model lab (3 weeks)

- Split by date: train on older complaints and evaluate on the most recent ones. This is more realistic than a random split, because the model always predicts the future.
- Eval set: 2,000 held-out complaints from the most recent period, plus 200 that Luis reviews by hand. On the 200, Luis also labels urgency (with a written rubric) and the key fields, because the data has no labels for them.
- Models: TF-IDF + logistic regression baseline; 3-4 local LLMs with Ollama (Llama, Qwen, Gemma and Mistral families); 2 low-cost Bedrock models in batch mode (if possible, one model family both locally and on Bedrock); full fine-tune (all layers) of a BERT-style encoder with PyTorch + Hugging Face; LoRA on a small LLM that outputs the full JSON. Track every run in MLflow.
- Done when: a public report shows a comparison table (macro-F1, p50/p95 latency, cost per 1,000 tickets, memory), field-level accuracy for extraction and urgency on the 200, error analysis and a model card, and one command reproduces the results.

## Phase 2.5: Public demo v1 (3-4 days)

- Build (Terraform, `infra/demo` stack): AWS Lambda runs the fine-tuned encoder on CPU. The LoRA LLM is too heavy for Lambda: its answers, and the local-model answers, are precomputed for sample tickets. One low-cost Bedrock model answers live, with a daily cap. A model selector shows each model's answer to the same ticket.
- All budget guardrails in `AGENTS.md` exist before the Bedrock call goes public.
- Done when: the public demo URL classifies a pasted ticket, and its expected cost is under US$1/month.

## Phase 3: API, agent, RAG, MCP (3 weeks)

- Build: FastAPI REST API; embeddings in PostgreSQL + pgvector with a retrieval eval (precision@k); LangGraph agent (classify → retrieve → draft → confidence check → human review); MCP server with tools to search complaints, classify a ticket, get stats and find similar cases; review queue whose corrections become training data; prompt-injection tests; pytest and evals in CI.
- Draft reply: agent assist. The agent suggests a reply to the support agent and shows similar past cases as evidence. It never sends anything to the consumer. Draft quality is rated on a hand-reviewed sample with a short rubric (an LLM judge is allowed only if it is checked against Luis's ratings).
- PII routing: tickets with personal data go only to local models. The CFPB already redacts personal data as XXXX, so PII detection is tested with synthetic personal data injected into sample narratives.
- Done when: the whole system runs end to end with docker compose, and CI fails if quality drops.

## Phase 4: Kubernetes (2 weeks)

- Build: one container per service; kind cluster; Helm charts; health checks; autoscaling; Kafka for the replay stream (archived complaints replayed in date order); Airflow DAG (ingest → dbt → drift check → retrain trigger).
- Done when: one command starts everything on kind and replayed tickets flow through the system.

## Phase 5: AWS platform (2 weeks, target before Mar 22, 2027)

- Build (Terraform, `infra/platform` stack, separate state from `infra/demo`): VPC (no NAT Gateway), EKS, RDS PostgreSQL + pgvector, S3, least-privilege IAM and SSM Parameter Store or Secrets Manager; GitHub Actions CI/CD with OIDC (no stored AWS keys) for both stacks; a nightly workflow that destroys the platform stack if it is still up.
- Done when: `terraform apply` and deploy work from CI, and `terraform destroy` on the platform stack leaves the demo untouched and live.

## Phase 6: Observability (2 weeks)

- Build: Prometheus + Grafana (latency, errors, cost per ticket, review queue size, accuracy over time); drift alert; LLM tracing with self-hosted Langfuse or OpenTelemetry; runbook; a simulated incident with a postmortem; load test with k6 or Locust (never against the public Bedrock demo); system design doc with diagram and ADRs.
- Done when: dashboards, postmortem and design doc are in the repo.

## Phase 7: Wrap-up (1 week)

- Build: the same classifier on Azure Container Apps with Terraform (Azure for Students credits); a 3-minute demo video; an article with the lab results.
- Done when: video and article are published.

## The project is done when

- The public GitHub repo has a README, architecture diagram, ADRs and the lab report.
- The live demo URL costs under US$1/month.
- Each stage is reproducible with one command.
- The 3-minute video, the article and the resume bullets with real numbers are ready.
