# streamlit_app.py
import streamlit as st
from matching_agent import MatchingAgent

st.set_page_config(page_title="Matching Agent", layout="wide")
st.title("LangGraph Matching Agent (Demo)")

agent = st.session_state.get("agent")
if agent is None:
    agent = MatchingAgent()
    st.session_state["agent"] = agent

uploaded = st.file_uploader("Upload job description (.txt)", type=["txt"])
if uploaded:
    jd_text = uploaded.read().decode("utf-8")
    agent.load_jd(jd_text)
    agent.run_full_pipeline()
    st.success("JD loaded and pipeline executed. Ask queries below.")

query = st.text_input("Ask the agent", "")
if st.button("Send") and query:
    resp = agent.query(query)
    st.markdown(f"**Agent:** {resp}")

# Show shortlist
if st.button("Show shortlist"):
    sl = agent.state.get("shortlist", [])
    st.write(sl)
    for cid in sl[:10]:
        r = agent.state["explainability_reports"].get(cid, {})
        st.write(f"**{r.get('name','-')}** — strengths: {r.get('strengths')}, recommendation: {r.get('recommendation')}")
