import pandas as pd
import streamlit as st

from utils import charts, lab, ui

ui.setup("Synthetic Users", "👥")
ui.header("Synthetic Users", "Generate and explore the simulated customer population (Modules 1, 2, 4 and 10).", "👥",
          "Platform")

tab1, tab2 = st.tabs(["Population explorer", "Notebook toolkit"])

with tab1:
    c1, c2, c3 = st.columns([1, 1, 2])
    n = c1.slider("Number of users", 10, 500, 100, key="su_n")
    seed = c2.number_input("Seed", 0, 99999, 42, key="su_seed")
    c3.caption("The same seed always gives the same population. Each user has a persona (Module 1), a shopping "
               "behaviour (Module 2) and a psychology profile (Module 4).")
    up = st.file_uploader("Or load a saved population (JSON)", type=["json"], key="su_upload")
    users = None
    if up is not None:
        try:
            users = lab.load_population_bytes(up.getvalue())
            st.success(f"Loaded {len(users)} users from the file.")
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not load the file: {exc}")
    if users is None:
        users = lab.population(int(n), int(seed))
    df = lab.population_frame(users) if users and "psychology" in users[0] else pd.DataFrame(users)

    k = st.columns(4)
    with k[0]:
        ui.kpi("Users", len(df))
    with k[1]:
        ui.kpi("Average age", f"{df['age'].mean():.0f}")
    with k[2]:
        ui.kpi("Average budget", f"Rs. {df['budget_amount'].mean():,.0f}")
    with k[3]:
        ui.kpi("Cities", df["city"].nunique())
    st.write("")
    a, b = st.columns(2)
    with a:
        st.markdown("**Occupations**")
        oc = df["occupation"].value_counts()
        st.plotly_chart(charts.simple_bar(oc.index.tolist(), oc.values.tolist()), use_container_width=True)
    with b:
        st.markdown("**Shopping behaviour**")
        bh = df["behavior"].value_counts()
        st.plotly_chart(charts.simple_bar(bh.index.tolist(), bh.values.tolist()), use_container_width=True)
    a, b = st.columns(2)
    with a:
        st.markdown("**Budget level**")
        bu = df["budget"].value_counts()
        st.plotly_chart(charts.simple_bar(bu.index.tolist(), bu.values.tolist()), use_container_width=True)
    with b:
        if "psy_price_sensitivity" in df:
            st.markdown("**Price sensitivity**")
            ps = df["psy_price_sensitivity"].value_counts()
            st.plotly_chart(charts.simple_bar(ps.index.tolist(), ps.values.tolist()),
                            use_container_width=True)
    st.subheader("Browse users")
    f1, f2 = st.columns(2)
    occ = f1.multiselect("Occupation", sorted(df["occupation"].unique()))
    beh = f2.multiselect("Behaviour", sorted(df["behavior"].unique()))
    view = df
    if occ:
        view = view[view["occupation"].isin(occ)]
    if beh:
        view = view[view["behavior"].isin(beh)]
    st.dataframe(view, use_container_width=True, hide_index=True)
    d1, d2 = st.columns(2)
    d1.download_button("Download users as CSV", ("﻿" + view.to_csv(index=False)).encode("utf-8"),
                       "synthetic_users.csv", "text/csv")
    if "psychology" in users[0]:
        d2.download_button("Save population as JSON (Module 1)", lab.population_json(users),
                           "synthetic_population.json", "application/json")
        pick = st.selectbox("Psychology profile of", [u["user_id"] for u in users], key="su_pick")
        chosen = next(u for u in users if u["user_id"] == pick)
        info = lab.psychology_info(chosen)
        st.write(f"**{chosen['name']}**: {info['description']}")
        st.json(info["scores"])

with tab2:
    st.caption("Module 10 Part A: the original notebook toolkit (simple personas, interview, feature ratings and journey).")
    c1, c2 = st.columns(2)
    count = c1.slider("Personas", 1, 20, 4, key="tk_n")
    tseed = c2.number_input("Seed", 0, 99999, 3, key="tk_seed")
    q = st.text_input("Interview question", "What do you prefer?", key="tk_q", max_chars=200)
    feats = st.text_input("Features to rate (comma separated)", "Discount Offers, Fast Delivery, Quality Checks, AI Assistant",
                          key="tk_f", max_chars=300)
    if st.button("Run toolkit", type="primary", key="tk_run"):
        names = [f.strip() for f in feats.split(",") if f.strip()]
        if not names or not q.strip():
            st.error("Enter a question and at least one feature.")
        else:
            for row in lab.toolkit(int(count), int(tseed), q.strip(), names):
                p = row["persona"]
                with st.container(border=True):
                    st.markdown(f"**{p['name']}** · {p['age']} · {p['occupation']} · {p['behavior']}")
                    st.write(f"**Answer:** {row['interview']['answer']}")
                    st.write("**Feature ratings:** " + ", ".join(f"{r['feature']} {r['rating']}/5" for r in row["features"]))
                    st.write("**Journey:** " + " → ".join(row["journey"]))
