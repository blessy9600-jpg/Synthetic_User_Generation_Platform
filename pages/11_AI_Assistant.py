import streamlit as st

from services import intel
from utils import ui
from utils.state import get_ai, pick_report

ui.setup("AI Assistant", "🤖")
ui.header("AI Product Improvement Assistant", "Ask how to improve the product. Answers use your saved analysis.", "🤖", "Planning")
a = pick_report("as_report")
if not a:
    st.stop()

ai = get_ai()
st.caption(("Answers come from Gemini, grounded in your analysis." if ai.live else
            "Demo mode: answers are built from your analysis and the simulated customers. Add a Gemini key for open-ended chat."))
ui.note("Advice is based on simulated customers. Check important decisions with real customers.")

hist_key = f"chat_{a['id']}"
history = st.session_state.setdefault(hist_key, [])


def respond(question: str) -> None:
    question = question.strip()[:300]
    if not question:
        return
    answer = None
    if ai.live:
        prompt = ("You are a product strategy assistant. Use ONLY the analysis below, which comes from simulated customers "
                  "and not real surveys. Give practical, specific advice in under 180 words and say when something is "
                  "uncertain.\n\n--- ANALYSIS ---\n" + intel.context_summary(a) + "\n--- QUESTION ---\n" + question)
        try:
            with st.spinner("Thinking…"):
                answer = {"text": ai.ask(prompt), "source": "gemini"}
        except Exception:  # noqa: BLE001 - fall back so the user still gets an answer
            answer = None
    if answer is None:
        with st.spinner("Reading your analysis…"):
            answer = intel.assistant_answer(a, question)
        if ai.live:
            answer["text"] = "Gemini did not respond, so this answer comes from your saved analysis.\n\n" + answer["text"]
    history.append({"q": question, "a": answer["text"], "source": answer["source"]})
    del history[:-20]


st.markdown("**Try a question**")
cols = st.columns(3)
for i, q in enumerate(intel.SUGGESTED_QUESTIONS):
    with cols[i % 3]:
        if st.button(q, key=f"as_q{i}"):
            respond(q)

for turn in history:
    with st.chat_message("user"):
        st.write(turn["q"])
    with st.chat_message("assistant"):
        st.write(turn["a"])
        st.caption("Gemini" if turn["source"] == "gemini" else "Based on your saved analysis")

typed = st.chat_input("Ask about this product…", key="as_input")
if typed:
    respond(typed)
    st.rerun()
if history and st.button("Clear conversation", key="as_clear"):
    history.clear()
    st.rerun()
