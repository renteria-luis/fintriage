# ADR 0002: SQS instead of Kafka, and no Airflow

- Status: accepted
- Date: 2026-12-13

## Context

The first plan used Kafka inside Kubernetes to replay archived complaints as a live stream, and an Airflow DAG (ingest → dbt → drift check → retrain trigger). The CFPB stopped publishing new narratives in Aug 2026, so the dataset is a fixed archive: there is no new data to ingest on a schedule.

## Decision

- **Ticket stream:** a replay script sends archived complaints in date order to an Amazon SQS queue. A worker reads the queue and runs the pipeline. Tickets that fail several times go to a dead-letter queue.
- **No Airflow:** retraining runs as a Kubernetes Job when enough human review corrections accumulate. Drift monitoring moves to Phase 6 (Prometheus alert).

## Alternatives

- **Kafka in Kubernetes:** a replayable log with many consumers. FinTriage has one consumer and a fixed input, so it would add memory use on kind and weeks of work without a real need.
- **Airflow:** a scheduler for recurring pipelines. With no new data there is no real recurring job, so it would be hard to justify.

## Consequences

- SQS is near US$0 (the free tier covers 1M requests per month) and adds real IAM work: the worker on EKS needs permission to read the queue.
- The local platform on kind needs AWS credentials to reach SQS. Unit tests use a fake SQS, so CI never touches AWS.
- In stream terms, SQS is a classic message broker (a message is deleted once processed), not a log like Kafka. Replaying the stream means running the replay script again.
