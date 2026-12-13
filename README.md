# FinTriage

AI triage for financial customer complaints. FinTriage reads each complaint, routes it to the right team, extracts key fields, flags urgency and drafts a suggested reply for the support agent. A built-in model lab compares local LLMs, API LLMs and fine-tuned models on the same task: accuracy, latency and cost per 1,000 tickets.

**Live demo:** coming soon · **Status:** Phase 0 (setup) · **Roadmap:** [docs/roadmap.md](docs/roadmap.md)

## The problem

Every company with customers receives complaints. Someone has to read each one, decide what it is about, send it to the right team, judge how urgent it is and reply. Misrouted tickets waste time and money. In regulated sectors such as banking and insurance, they also create legal risk.

## What FinTriage does

For each complaint, FinTriage:

1. Predicts the product and the issue, which decide the team it goes to.
2. Extracts key fields as JSON (amount, dates, account type).
3. Scores urgency and detects personal data. Tickets with personal data are processed only by local models.
4. Retrieves similar past complaints and drafts a suggested reply for the support agent, with those cases shown as evidence (RAG).
5. Sends low-confidence cases to a human review queue. Reviewer corrections become new training data.

## The question it answers

For this task, should a company use a local model (free and private), a paid API model, or a small fine-tuned model? How accurate is each one, and what does it cost per 1,000 tickets?

## Results

Coming in Phase 2. Every number will be reproducible with one command.

| Model | Type | Macro-F1 | Latency p50 / p95 | Cost per 1,000 tickets | Memory |
|---|---|---|---|---|---|
| TF-IDF + logistic regression | Baseline | TBD | TBD | TBD | TBD |
| Local LLMs (Ollama) | Local | TBD | TBD | TBD | TBD |
| Amazon Bedrock models | API | TBD | TBD | TBD | TBD |
| Fine-tuned encoder | Fine-tuned | TBD | TBD | TBD | TBD |
| Small LLM with LoRA | Fine-tuned | TBD | TBD | TBD | TBD |

## Success metrics

- Routing quality: macro-F1 for product and issue, measured on complaints newer than the training data.
- Automation rate: share of tickets routed without human review, at a fixed precision.
- Latency: p50 and p95 per ticket.
- Cost: US$ per 1,000 tickets, for each model.
- Retrieval quality: precision@k for similar past cases.
- Demo cost: the always-on public demo costs under US$1/month.

Targets are set after the Phase 2 baseline.

## Architecture

1. **Model lab (laptop):** model comparisons, fine-tuning and evaluation, tracked in MLflow.
2. **Platform (Kubernetes):** API, agent, database, RAG, review queue and monitoring. Runs locally on kind, and on Amazon EKS only during demo sessions.
3. **Public demo (always on, near-free):** static page on S3 + CloudFront, and AWS Lambda running the fine-tuned encoder on CPU plus one low-cost Bedrock model with a daily cap. Answers from the other models are precomputed for sample tickets.

Architecture diagram: coming in Phase 6.

## Tech stack

- **ML:** PyTorch, Hugging Face, scikit-learn, LoRA, Ollama, Amazon Bedrock, MLflow
- **Data:** PostgreSQL + pgvector, dbt, Pydantic, Kafka, Airflow
- **Apps and agents:** FastAPI, LangGraph, MCP
- **Infrastructure:** Docker, Kubernetes (kind, EKS), Helm, Terraform, AWS (Lambda, S3, CloudFront, DynamoDB, RDS), Azure Container Apps, GitHub Actions with OIDC
- **Observability:** Prometheus, Grafana, Langfuse / OpenTelemetry, k6 / Locust

## Development

```bash
conda env create -f environment.yml
conda activate fintriage
pre-commit install
pytest
```

## Data

Complaint narratives come from the public [CFPB Consumer Complaint Database narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/), covering Dec 2011 to Aug 2026. The CFPB stopped publishing new narratives in Aug 2026, so FinTriage simulates a live stream by replaying archived complaints in date order.

Narratives are unverified allegations by consumers. FinTriage routes tickets; it does not rank or judge companies. This project is not affiliated with the CFPB.
