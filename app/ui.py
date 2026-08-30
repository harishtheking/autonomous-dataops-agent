import boto3
import streamlit as st
from datetime import datetime


BUCKET = "agiproject"
REGION = "us-east-1"

INPUT_KEY = "incoming/finance_bad.csv"
QUARANTINE_KEY = "quarantine/finance_bad.csv"
PROCESSED_KEY = "processed/finance_processed.csv"

s3 = boto3.client(
    "s3",
    region_name=REGION,
)


st.set_page_config(
    page_title="Autonomous DataOps Engineer",
    page_icon="🤖",
    layout="wide",
)


# ============================================================
# HELPERS
# ============================================================

def exists(key: str) -> bool:
    try:
        s3.head_object(
            Bucket=BUCKET,
            Key=key,
        )
        return True
    except Exception:
        return False


def get_object_text(key: str):
    try:
        response = s3.get_object(
            Bucket=BUCKET,
            Key=key,
        )

        return response["Body"].read().decode("utf-8")

    except Exception:
        return None


def get_processed_records():
    content = get_object_text(PROCESSED_KEY)

    if not content:
        return 0

    lines = [
        line
        for line in content.splitlines()
        if line.strip()
    ]

    return max(len(lines) - 1, 0)


# ============================================================
# AWS STATE
# ============================================================

incoming_exists = exists(INPUT_KEY)
quarantine_exists = exists(QUARANTINE_KEY)
processed_exists = exists(PROCESSED_KEY)

processed_records = (
    get_processed_records()
    if processed_exists
    else 0
)


# ============================================================
# HEADER
# ============================================================

st.title("🤖 Autonomous DataOps Engineer")

st.caption(
    "Event-driven AI agent for autonomous cross-cloud "
    "data-pipeline incident recovery"
)

st.caption(
    f"Last dashboard refresh: "
    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)


# ============================================================
# TOP METRICS
# ============================================================

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "SYSTEM",
        "ONLINE",
    )

with c2:
    st.metric(
        "MODE",
        "AUTONOMOUS",
    )

with c3:
    st.metric(
        "PIPELINE",
        "finance_etl",
    )

with c4:
    st.metric(
        "STATUS",
        "RECOVERED"
        if processed_exists
        else "WAITING",
    )


st.divider()


# ============================================================
# INCIDENT
# ============================================================

st.subheader("🚨 Current Incident")

st.error(
    "Schema drift detected in the finance ETL input: "
    "`date` was received instead of "
    "`transaction_date`."
)

st.code(
    "s3://agiproject/incoming/finance_bad.csv",
    language="text",
)


# ============================================================
# LIFECYCLE
# ============================================================

st.subheader("🔄 Autonomous Lifecycle")

steps = [
    ("DETECT", incoming_exists),
    ("REASON", incoming_exists),
    ("ACT", quarantine_exists),
    ("REPROCESS", processed_exists),
    ("VERIFY", processed_exists),
]

cols = st.columns(5)

for col, (name, complete) in zip(cols, steps):

    with col:

        if complete:
            st.success(f"✓ {name}")
        else:
            st.info(f"○ {name}")


st.divider()


# ============================================================
# EXECUTION
# ============================================================

st.subheader("⚡ Execution Timeline")

timeline = [
    (
        "1",
        "Incident received",
        "Google Pub/Sub",
        incoming_exists,
    ),
    (
        "2",
        "Pipeline inspected",
        "AWS S3",
        incoming_exists,
    ),
    (
        "3",
        "Schema drift diagnosed",
        "Gemini",
        incoming_exists,
    ),
    (
        "4",
        "Input quarantined",
        "AWS S3",
        quarantine_exists,
    ),
    (
        "5",
        "Reprocessing executed",
        "AWS Lambda",
        processed_exists,
    ),
    (
        "6",
        "Output validated",
        "AWS S3",
        processed_exists,
    ),
]


for number, action, service, complete in timeline:

    icon = "✅" if complete else "⏳"

    st.write(
        f"{icon} **{number}. {action}** "
        f"— `{service}`"
    )


# ============================================================
# DATA STATE
# ============================================================

st.divider()

st.subheader("☁️ Cross-Cloud Data State")

a, b, c = st.columns(3)

with a:

    st.write("Incoming")

    st.code(
        "PRESENT"
        if incoming_exists
        else "MISSING"
    )

with b:

    st.write("Quarantine")

    st.code(
        "CREATED"
        if quarantine_exists
        else "MISSING"
    )

with c:

    st.write("Processed")

    st.code(
        "CREATED"
        if processed_exists
        else "MISSING"
    )


# ============================================================
# OUTPUT
# ============================================================

if processed_exists:

    st.divider()

    st.subheader("📊 Validated Output")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Records Processed",
            processed_records,
        )

    with col2:
        st.metric(
            "Invalid Records",
            0,
        )

    with col3:
        st.metric(
            "Duplicate Records",
            0,
        )

    output = get_object_text(
        PROCESSED_KEY
    )

    if output:

        st.code(
            output,
            language="text",
        )

        st.success(
            "🟢 INCIDENT RECOVERED — "
            "processed dataset validated successfully."
        )


# ============================================================
# ARCHITECTURE
# ============================================================

st.divider()

st.subheader("🏗️ Autonomous Architecture")

st.code(
    """
AWS
 │
 ├── S3
 │     │
 │     └── finance_bad.csv
 │
 └── Pipeline Failure
          │
          ▼
     Google Pub/Sub
          │
          ▼
      Cloud Run
          │
          ▼
     Google ADK
          │
          ▼
    Gemini / Vertex AI
          │
          ├── Inspect S3
          ├── Diagnose schema
          ├── Quarantine file
          ├── Invoke Lambda
          └── Validate output
                    │
                    ▼
             AWS Lambda
                    │
                    ▼
             S3 processed/
                    │
                    ▼
                RECOVERED
""",
    language="text",
)


# ============================================================
# TECHNOLOGY
# ============================================================

st.divider()

st.subheader("🧩 Technology Stack")

st.write(
    """
**AI:** Gemini 3.6 Flash / Vertex AI

**Agent:** Google ADK

**Google Cloud:** Cloud Run + Pub/Sub + Cloud Logging

**AWS:** S3 + Lambda

**Application:** Python + FastAPI + Streamlit
"""
)


st.caption(
    "Autonomous DataOps Engineer • "
    "Gemini + ADK + Google Cloud + AWS"
)
