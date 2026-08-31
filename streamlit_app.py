import asyncio
import streamlit as st

from app.agent import root_agent


st.set_page_config(
    page_title="Autonomous DataOps Engineer",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 Autonomous DataOps Engineer")
st.caption("AI agent for autonomous pipeline incident response")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("System", "ONLINE")

with col2:
    st.metric("Pipeline", "finance_etl")

with col3:
    st.metric("Severity", "HIGH")

st.divider()

st.subheader("Incident")

st.info(
    "Simulated finance ETL failure: incoming file contains "
    "`date` instead of the expected `transaction_date`."
)

if st.button("🚨 Investigate Incident", type="primary"):

    with st.spinner("Agent is investigating..."):

        prompt = """
Investigate the current finance_etl incident.

Use the available tools.
Determine the root cause of the failure.
Recommend the safest recovery action.

Do not claim that remediation has actually been executed.
"""

        try:
            from google.adk.runners import InMemoryRunner

            runner = InMemoryRunner(agent=root_agent)

            async def run_agent():
                response_parts = []

                async for event in runner.run_async(
                    user_id="demo-user",
                    session_id="demo-session",
                    new_message=prompt,
                ):
                    if getattr(event, "content", None):
                        response_parts.append(str(event.content))

                return "\n".join(response_parts)

            result = asyncio.run(run_agent())

            st.success("Investigation completed")

            st.subheader("Agent Investigation")
            st.markdown(result)

        except Exception as exc:
            st.error(f"Agent execution failed: {exc}")
