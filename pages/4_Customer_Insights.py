import streamlit as st

from utils import charts, insights, ui
from utils.state import pick_report

ui.setup("Customer Insights", "💬")
ui.header("Customer Sentiment and Personas", "How different simulated customers feel, and why.", "💬", "Analysis")
a = pick_report("ci_report")
if not a:
    st.stop()
r = a["result"]
s = r["sentiment"]
ui.note(r["disclaimer"])

left, right = st.columns([1, 1])
with left:
    st.subheader("Sentiment prediction")
    st.plotly_chart(charts.sentiment_pie(s["positive"], s["neutral"], s["negative"]), use_container_width=True)
with right:
    st.subheader("Purchase interest")
    k = st.columns(2)
    with k[0]:
        ui.kpi("Score", r["purchase_interest"]["score"], " / 100", icon="🎯", help="Simulated purchase interest, 0 to 100.")
    with k[1]:
        ui.kpi("Level", r["purchase_interest"]["level"], icon="📶", help="High is 65 or more, Medium 40 to 64, Low below 40.")
    st.write("")
    st.write(r["purchase_interest"]["explanation"])
    st.table({"Sentiment": ["Positive", "Neutral", "Negative"],
              "Share": [f"{s['positive']}%", f"{s['neutral']}%", f"{s['negative']}%"]})

st.subheader("Five simulated customers")
st.caption("These people are invented by the analysis to show how different shoppers might react. They are not surveyed customers.")
for p in r["personas"]:
    with st.container(border=True):
        top = st.columns([3, 1])
        top[0].markdown(f"**{p['name']}**")
        top[1].markdown(f"Interest: **{p.get('purchase_interest', '')}**")
        st.caption(p.get("profile", ""))
        st.write(p.get("reaction", ""))
        if p.get("quote"):
            st.markdown(f"> “{p['quote']}”")
        a1, a2 = st.columns(2)
        with a1:
            st.markdown("**Positive points**")
            ui.bullets(p.get("positives") or ["None noted."])
        with a2:
            st.markdown("**Concerns**")
            ui.bullets(p.get("concerns") or ["None noted."])

st.subheader("Ask the personas a question")
st.caption("The five personas answer in their own voice (Module 5). Their answers reflect their shopping style, not real opinions.")
question = st.text_input("Your question", "What would make you buy this product?", max_chars=200, key="ci_question")
if st.button("Ask all five", key="ci_ask"):
    if not question.strip():
        st.error("Type a question first.")
    else:
        for row in insights.ask_personas(a, question.strip()):
            with st.container(border=True):
                st.markdown(f"**{row['name']}** · {row['occupation']} · {row['behavior']} · "
                            f"{'would buy' if row['would_buy'] else 'would not buy'}")
                st.write(row["answer"])
