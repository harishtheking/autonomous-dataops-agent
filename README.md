# 🤖 Autonomous DataOps Engineer

> An event-driven AI agent that investigates data-pipeline incidents and autonomously performs controlled recovery across Google Cloud and AWS.

## 🏆 Hackathon Track

**The Taskmaster**

The system watches for a pipeline failure event, reasons over the available evidence, executes a multi-step recovery workflow, and verifies the result without requiring a human to drive each step.

---

## Problem

Data pipeline failures frequently require engineers to manually:

1. Discover the failure.
2. Inspect the affected data.
3. Diagnose the root cause.
4. Decide on a recovery action.
5. Execute remediation.
6. Validate the output.

This creates operational delays and repetitive work for data engineering teams.

---

## Solution

The **Autonomous DataOps Engineer** converts that reactive process into an event-driven agent workflow.

When a pipeline incident occurs:

```text
Pipeline Failure
      ↓
Google Pub/Sub
      ↓
Cloud Run
      ↓
Google ADK + Gemini
      ↓
AWS S3 Investigation
      ↓
Root Cause Diagnosis
      ↓
S3 Quarantine
      ↓
AWS Lambda Reprocessing
      ↓
Output Validation
      ↓
🟢 RECOVERED
```

The important agent loop is:

```text
OBSERVE → REASON → ACT → VERIFY
```

This project is intentionally built as an agent, rather than a simple chatbot: the model uses tools, evaluates tool results, chooses subsequent actions, executes cloud operations, and verifies the final state.

---

# Hero Scenario — Finance ETL Schema Drift

The incoming AWS S3 dataset contains:

```text
transaction_id
customer_id
amount
date
```

The expected schema is:

```text
transaction_id
customer_id
amount
transaction_date
```

The agent identifies:

```text
date → transaction_date
```

and autonomously performs:

```text
1. Inspect S3 input
2. Read the CSV
3. Detect schema drift
4. Quarantine the original file
5. Invoke AWS Lambda
6. Reprocess the dataset
7. Validate the processed output
8. Declare RECOVERED
```

---

# Architecture

```text
                         ┌──────────────────────┐
                         │       AWS S3         │
                         │   Incoming Dataset   │
                         └──────────┬───────────┘
                                    │
                              Pipeline Failure
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │    Google Pub/Sub    │
                         │   Incident Event     │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │     Cloud Run        │
                         │ FastAPI Agent Service│
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │      Google ADK      │
                         │   Agent Orchestration│
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │ Gemini 3.6 Flash     │
                         │     Vertex AI        │
                         └──────────┬───────────┘
                                    │
                               Tool Calls
                                    │
                         ┌──────────┴───────────┐
                         │                      │
                         ▼                      ▼
                ┌────────────────┐    ┌────────────────┐
                │     AWS S3     │    │  AWS Lambda    │
                │ Inspect/Read   │    │  Reprocessing  │
                │ Quarantine     │    │ Transformation │
                └───────┬────────┘    └───────┬────────┘
                        │                     │
                        └──────────┬──────────┘
                                   ▼
                         ┌──────────────────────┐
                         │  Processed Dataset  │
                         │      Validation     │
                         └──────────┬───────────┘
                                    ▼
                              🟢 RECOVERED

                    ┌────────────────────────────┐
                    │    Streamlit Dashboard     │
                    │ Operational Visibility     │
                    └────────────────────────────┘
```

---

# Technology Stack

## Google Cloud

- **Gemini 3.6 Flash**
- **Vertex AI**
- **Google Agent Development Kit (ADK)**
- **Cloud Run**
- **Pub/Sub**
- **Cloud Logging**

## AWS

- **Amazon S3**
- **AWS Lambda**
- **AWS IAM**

## Application

- Python
- FastAPI
- Streamlit
- Boto3

---

# Agent Tools

The agent currently uses controlled tools for the real AWS workflow:

```python
inspect_s3_file()
read_s3_csv()
quarantine_s3_file()
trigger_reprocessing()
validate_s3_output()
```

These tools provide the bridge between Gemini's reasoning and the cloud infrastructure.

The agent does **not** receive unrestricted shell access.

---

# Component Responsibilities

| Component | Responsibility |
|---|---|
| Gemini 3.6 Flash | Reasoning and action selection |
| Google ADK | Agent runtime and tool orchestration |
| Pub/Sub | Event-driven incident delivery |
| Cloud Run | Hosts the autonomous agent service |
| S3 | Stores incoming, quarantined, and processed data |
| Lambda | Performs the actual serverless reprocessing |
| Cloud Logging | Observability and execution evidence |
| Streamlit | Human-readable operations dashboard |

---

# Event Flow

Example incident:

```json
{
  "incident_id": "INC-DEMO-001",
  "pipeline": "finance_etl",
  "event": "PIPELINE_FAILED",
  "source": "aws",
  "bucket": "agiproject",
  "object": "incoming/finance_bad.csv",
  "reason": "schema_mismatch"
}
```

The event is published to:

```text
dataops-incidents
```

Pub/Sub pushes the event to:

```text
POST /events/pubsub
```

on the Cloud Run agent service.

---

# Autonomous Recovery

The production-style recovery flow is:

```text
1. Incident received
2. Agent started
3. S3 input inspected
4. CSV schema read
5. Schema drift diagnosed
6. Failed input quarantined
7. AWS Lambda invoked
8. Corrected dataset generated
9. Output validated
10. Incident marked RECOVERED
```

---

# Observability

The Cloud Run service emits structured events such as:

```text
INCIDENT_RECEIVED
AGENT_STARTED
S3_INSPECTION_SUCCESS
S3_SCHEMA_READ
SCHEMA_DRIFT_DETECTED
S3_FILE_QUARANTINED
LAMBDA_REPROCESS_STARTED
LAMBDA_REPROCESS_SUCCESS
OUTPUT_VALIDATION_SUCCESS
INCIDENT_RECOVERED
```

These logs create an execution trail suitable for troubleshooting and demonstration.

---

# Safety and Reliability

Key design decisions:

- The failed file is quarantined before reprocessing.
- AWS access is scoped to the required S3 prefixes and Lambda function.
- Cloud Run uses a dedicated Google service account.
- AWS credentials are kept outside the source repository.
- Output is validated before the incident is declared recovered.
- Structured Cloud Run logging provides execution evidence.
- Pub/Sub provides event-driven delivery.

---

# Project Structure

```text
Dataops-Agent/
│
├── app/
│   ├── agent.py
│   ├── aws_tools.py
│   ├── server.py
│   └── ui.py
│
├── demo/
├── streamlit_app.py
│
├── Dockerfile
├── requirements.txt
├── README.md
└── .gitignore
```

---

# Local Development

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

# Streamlit Dashboard

Run:

```bash
python -m streamlit run app/ui.py \
  --server.address 0.0.0.0 \
  --server.port 8501
```

The dashboard provides operational visibility into:

- pipeline state
- incident lifecycle
- S3 data state
- processed output
- cross-cloud architecture

The dashboard is a monitoring interface; the autonomous workflow is triggered by the Pub/Sub event path.

---

# Agent Service

Run locally with:

```bash
uvicorn app.server:app \
  --host 0.0.0.0 \
  --port 8080
```

Health endpoint:

```text
GET /
```

Pub/Sub endpoint:

```text
POST /events/pubsub
```

---

# Google Cloud Deployment

The agent is deployed to **Google Cloud Run**.

The container image is stored in **Artifact Registry**.

The event path is:

```text
Google Pub/Sub
      ↓
Cloud Run
      ↓
FastAPI
      ↓
Google ADK
      ↓
Gemini / Vertex AI
      ↓
AWS tools
```

---

# AWS Resources

S3 bucket used by the demo:

```text
agiproject
```

Expected prefixes:

```text
incoming/
quarantine/
processed/
```

Example:

```text
s3://agiproject/incoming/finance_bad.csv
s3://agiproject/quarantine/finance_bad.csv
s3://agiproject/processed/finance_processed.csv
```

Lambda function:

```text
dataops-finance-reprocessor
```

---

# Demo Scenario

## Failure

The incoming file contains:

```text
date
```

instead of:

```text
transaction_date
```

## Agent Decision

The agent identifies the mismatch from the actual S3 dataset and determines that controlled recovery is appropriate.

## Recovery

```text
Quarantine
    ↓
Lambda Reprocess
    ↓
Processed Dataset
    ↓
Validation
```

## Result

```text
Records processed: 3
Invalid records:   0
Duplicate records: 0
Schema valid:      true

FINAL STATUS: RECOVERED
```

---

# Why This Is an Agent

This system is not a chatbot with a polished interface.

The agent:

- receives an external event,
- gathers evidence through tools,
- reasons over tool results,
- decides what action to take,
- executes real cloud operations,
- observes the resulting state,
- validates the outcome.

The key behavioral loop is:

```text
OBSERVE → REASON → ACT → VERIFY
```

---

# Design Philosophy

The system intentionally separates reasoning from execution:

```text
Gemini
  = reasoning

ADK
  = orchestration

Cloud Run
  = agent runtime

Pub/Sub
  = event delivery

S3
  = data storage

Lambda
  = data transformation

Streamlit
  = operational visibility
```

This separation keeps the agent focused on **decision-making and orchestration**, while deterministic cloud components perform the actual data operations.

---

# Current Scope

The current implementation demonstrates a real cross-cloud autonomous recovery workflow centered on schema-drift incidents.

The project prioritizes:

- autonomous execution
- controlled remediation
- cloud interoperability
- verification
- observability
- reproducibility

---

# Demo / Submission

The intended demonstration shows:

```text
AWS failure
    ↓
Google Pub/Sub
    ↓
Cloud Run
    ↓
ADK + Gemini
    ↓
AWS S3 investigation
    ↓
S3 quarantine
    ↓
AWS Lambda
    ↓
Processed output
    ↓
Validation
    ↓
🟢 INCIDENT RECOVERED
```

---

# Built For

**All Things Agentic Hackathon**

Track:

**The Taskmaster**

---

# Built With

**Gemini 3.6 Flash • Google ADK • Vertex AI • Cloud Run • Pub/Sub • AWS S3 • AWS Lambda • Python • FastAPI • Streamlit • Boto3**
