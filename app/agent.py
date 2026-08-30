from typing import Any, Dict

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from app.aws_tools import (
    inspect_s3_file,
    read_s3_csv,
    quarantine_s3_file,
    trigger_reprocessing,
    validate_s3_output,
)

load_dotenv()


root_agent = Agent(
    name="dataops_agent",
    model="gemini-3.6-flash",

    description=(
        "Autonomous DataOps agent that investigates AWS data incidents, "
        "performs controlled remediation, handles retryable failures, "
        "and validates recovery."
    ),

    instruction="""
You are an autonomous DataOps Engineer.

You must resolve the supplied pipeline incident using the real AWS
environment.

STANDARD WORKFLOW:

1. Inspect the S3 input.
2. Read the input CSV.
3. Diagnose the root cause.
4. Quarantine the unsafe input when required.
5. Trigger reprocessing.
6. Validate the output.

TRANSIENT FAILURE RULE:

If trigger_reprocessing returns:

status = FAILURE
and
retryable = true

you may retry the action ONE time.

For the retry, call trigger_reprocessing again.

Do not retry more than once.

If the retry succeeds:
continue to validation.

If the retry fails:
stop and report ESCALATED.

IMPORTANT:

Only report actions that were actually executed.

Never invent results.

A successful Lambda response must be observed before claiming
the reprocessing succeeded.

EXPECTED SCHEMA:

transaction_id
customer_id
amount
transaction_date

KNOWN SCHEMA DRIFT:

date -> transaction_date

Return exactly:

## INCIDENT
## ROOT CAUSE
## EVIDENCE
## ACTIONS EXECUTED
## VERIFICATION
## FINAL STATUS
## CONFIDENCE

FINAL STATUS must be:

RECOVERED

or:

ESCALATED
""",

    tools=[
        inspect_s3_file,
        read_s3_csv,
        quarantine_s3_file,
        trigger_reprocessing,
        validate_s3_output,
    ],
)


async def run_incident_async(
    incident: Dict[str, Any]
) -> str:

    runner = InMemoryRunner(
        agent=root_agent,
        app_name="dataops_agent",
    )

    session = await runner.session_service.create_session(
        app_name="dataops_agent",
        user_id="dataops-system",
    )

    prompt = f"""
Process this incident autonomously:

{incident}

Use the available tools and execute the appropriate recovery.
"""

    message = types.Content(
        role="user",
        parts=[
            types.Part.from_text(text=prompt)
        ],
    )

    final_parts = []

    async for event in runner.run_async(
        user_id="dataops-system",
        session_id=session.id,
        new_message=message,
    ):

        if event.is_final_response():

            if event.content and event.content.parts:

                for part in event.content.parts:

                    if getattr(part, "text", None):
                        final_parts.append(
                            part.text
                        )

    return "\n".join(final_parts)


def run_incident(
    incident: Dict[str, Any]
) -> str:

    import asyncio

    return asyncio.run(
        run_incident_async(incident)
    )
