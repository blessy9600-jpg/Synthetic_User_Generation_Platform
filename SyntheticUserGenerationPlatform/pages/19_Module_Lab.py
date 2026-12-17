import streamlit as st

from config import CATEGORIES  # noqa: F401  (kept for parity with other pages)
from utils import charts, lab, ui

ui.setup("Module Lab", "🧪", permission="create")
ui.header("Module Lab", "Use every original platform module directly.", "🧪", "Platform")
st.write("Use the original platform modules directly: interviews and memory, feature tests, journeys, the "
         "multi-agent pipeline, the database and the experiment manager. All data here is simulated.")
ui.note()

TECH = ["Low", "Medium", "High"]
CATS = ["Technology", "Shopping", "Education", "Finance", "Healthcare"]  # the categories Module 6 understands

t1, t2, t3, t4, t5, t6 = st.tabs(["Interview and memory", "Feature testing", "User journey", "Multi-agent pipeline",
                                  "Database and experiments", "Product testing (Module 6)"])

with t1:
    st.caption("Modules 1–5: create a synthetic user, interview them, and check their answers against what they said earlier.")
    seed = st.number_input("User seed", 0, 99999, 7, key="lab_seed_i")
    user = lab.make_user(int(seed))
    st.write(f"**{user['name']}**, {user['age']}, {user['occupation']} · {user['behavior']} · budget about "
             f"₹{user['budget_amount']:,}")
    qs = st.text_area("Questions (one per line; leave empty to use the defaults)", "", height=100, key="lab_q")
    price = st.number_input("Price to check against their stated budget (₹, 0 to skip)", 0, 10_000_000, 5000,
                            key="lab_price_i")
    if st.button("Run interview", type="primary", key="lab_run_i"):
        res = lab.interview(user, [q.strip() for q in qs.splitlines() if q.strip()], price or None)
        for row in res["transcript"]:
            st.markdown(f"**Q:** {row['question']}  \n**A:** {row['answer']}")
        if res.get("consistency"):
            decision, message = res["consistency"]
            (st.success if decision == "yes" else st.warning if decision == "stretch" else st.error)(message)
        with st.expander("Memory (Module 3)"):
            st.dataframe(res["memory"], use_container_width=True, hide_index=True)
    st.subheader("Survey")
    sq = st.text_input("One question for many users", "What matters most to you when buying online?", key="lab_sq")
    sn = st.slider("Number of users", 5, 100, 20, key="lab_sn")
    if st.button("Run survey", key="lab_run_s"):
        st.dataframe(lab.survey(sn, sq, int(seed)), use_container_width=True, hide_index=True)

with t2:
    st.caption("Module 6 (Part A): simulated users rate each feature from 1 to 5.")
    feats = st.text_area("Features (one per line)", "Free Delivery\nCash on Delivery\nAI Recommendations\nQuality Guarantee",
                         key="lab_feats")
    fn = st.slider("Number of users", 10, 200, 50, key="lab_fn")
    if st.button("Test features", type="primary", key="lab_run_f"):
        names = [f.strip() for f in feats.splitlines() if f.strip()]
        if not names:
            st.error("Add at least one feature.")
        else:
            table = lab.feature_summary(names, fn, 11)
            st.plotly_chart(charts.score_bar(table["Feature"].tolist(), table["Average rating"].tolist()),
                            use_container_width=True)
            st.dataframe(table, use_container_width=True, hide_index=True)

with t3:
    st.caption("Module 7: the steps a user takes from opening the app to paying, and where they drop off.")
    jseed = st.number_input("User seed", 0, 99999, 3, key="lab_seed_j")
    c1, c2, c3 = st.columns(3)
    pname = c1.text_input("Product name", "Smartwatch", key="lab_pn")
    pprice = c2.number_input("Price (₹)", 1, 10_000_000, 5000, key="lab_pp")
    pcat = c3.selectbox("Category", CATS, key="lab_pc")
    if st.button("Simulate journey", type="primary", key="lab_run_j"):
        u = lab.make_user(int(jseed))
        res = lab.journey(u, lab.product(pname or "Product", int(pprice), pcat, "Medium"), int(jseed))
        st.write(f"**{u['name']}** ({u['occupation']}, {u['behavior']}) rated it "
                 f"{res['reaction']['rating']}/5 and {'would' if res['reaction']['would_buy'] else 'would not'} buy.")
        st.write("**Planned journey:** " + " → ".join(res["steps"]))
        st.dataframe(res["outcome"], use_container_width=True, hide_index=True)

with t4:
    st.caption("Module 8: persona, interview, product-testing, journey and analytics agents coordinated by an orchestrator.")
    c1, c2, c3, c4 = st.columns(4)
    an = c1.text_input("Product name", "Smartwatch", key="lab_an")
    ap = c2.number_input("Price (₹)", 1, 10_000_000, 5000, key="lab_ap")
    ac = c3.selectbox("Category", CATS, key="lab_ac")
    at = c4.selectbox("Technology level", TECH, index=2, key="lab_at")
    prod = lab.product(an or "Product", int(ap), ac, at)
    an_n = st.slider("Customers for the population run", 10, 300, 60, key="lab_agn")
    an_seed = st.number_input("Seed", 0, 99999, 42, key="lab_aseed")
    b1, b2 = st.columns(2)
    if b1.button("Run one user through all agents", key="lab_run_a1"):
        res = lab.one_user_pipeline(prod, int(an_seed))
        st.write(f"**{res['persona']['name']}**: {res['persona']['occupation']}, {res['persona']['behavior']}")
        st.json({k: res[k] for k in ("interview", "testing", "journey", "product_reaction") if k in res})
        st.dataframe(res["log"], use_container_width=True, hide_index=True)
    if b2.button("Run the population pipeline", type="primary", key="lab_run_ap"):
        with st.spinner("Running the agents…"):
            res, text = lab.population_pipeline(prod, an_n, int(an_seed))
        st.text(text)
        fn = lab.journey_funnel(res["outcomes"])
        st.markdown("**Shopping journey funnel (Module 7)**")
        st.dataframe(fn["funnel"], use_container_width=True, hide_index=True)
        st.caption(f"Most users who leave do so at: {fn['drop_step'] or 'nobody dropped off'}.")
        st.dataframe(res["log"], use_container_width=True, hide_index=True)
        st.download_button("Download text report", text.encode("utf-8"), "agent_report.txt", "text/plain")

with t5:
    st.caption("Modules 9 and 10: the SQLite database and the experiment manager. Every analysis you run also saves its experiment here.")
    info = lab.database_info()
    st.write("**Database (Module 9)**")
    st.caption(f"{info['path']} · {info['size_kb']} KB")
    st.json(info["counts"])
    st.download_button("Download a backup of the whole database", lab.backup_bytes(), "synthetic_users_backup.db",
                       "application/octet-stream", key="lab_backup")
    st.subheader("Run a saved experiment")
    c1, c2, c3, c4 = st.columns(4)
    en = c1.text_input("Product name", "Smartwatch", key="lab_en")
    ep = c2.number_input("Price (₹)", 1, 10_000_000, 5000, key="lab_ep")
    ec = c3.selectbox("Category", CATS, key="lab_ec")
    et = c4.selectbox("Technology level", TECH, index=2, key="lab_et")
    e1, e2 = st.columns(2)
    en_n = e1.slider("Customers", 10, 300, 100, key="lab_en_n")
    e_seed = e2.number_input("Seed", 0, 99999, 42, key="lab_eseed")
    if st.button("Run and save experiment", type="primary", key="lab_run_e"):
        try:
            with st.spinner("Running the experiment…"):
                out = lab.run_experiment(lab.product(en or "Product", int(ep), ec, et), en_n, int(e_seed))
            st.success(f"Saved as experiment #{out['experiment_id']}.")
        except Exception as exc:  # noqa: BLE001
            st.error(f"The experiment failed and was recorded as Failed ({type(exc).__name__}).")

    table = lab.experiments_table()
    st.subheader("Saved experiments")
    if table.empty:
        st.info("No experiments yet. Run one above or analyse a product.")
    else:
        st.dataframe(table, use_container_width=True, hide_index=True)
        ids = table["experiment_id"].tolist()
        chosen = st.selectbox("Experiment", ids, key="lab_eid")
        x1, x2, x3 = st.columns(3)
        if x1.button("Show report", key="lab_show"):
            st.text(lab.experiment_text(int(chosen)))
        if x2.button("Re-run and verify", key="lab_verify"):
            res = lab.verify(int(chosen))
            (st.success if res["identical"] else st.warning)(
                "Identical result: the simulation is reproducible." if res["identical"] else "The result differs.")
            st.json(res)
        with x3:
            sure = st.checkbox("Confirm delete", key="lab_del_ok")
            if st.button("Delete experiment", disabled=not sure, key="lab_del"):
                lab.remove_experiment(int(chosen))
                st.success("Experiment deleted.")
                st.rerun()
        picks = st.multiselect("Compare experiments", ids, key="lab_cmp")
        if len(picks) >= 2:
            st.dataframe(lab.compare([int(i) for i in picks]), use_container_width=True, hide_index=True)

    st.subheader("Read-only SQL console")
    sql = st.text_area("SELECT query", "SELECT experiment_id, product, purchase_intent FROM experiments", key="lab_sql")
    if st.button("Run query", key="lab_run_sql"):
        try:
            st.dataframe(lab.select(sql), use_container_width=True, hide_index=True)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

with t6:
    st.caption("Module 6 Parts B and C: test a product on synthetic users, break the result down and sweep prices.")
    c1, c2, c3, c4 = st.columns(4)
    tn = c1.text_input("Product name", "Smartwatch", key="lab_tn")
    tp = c2.number_input("Price (₹)", 1, 10_000_000, 5000, key="lab_tp")
    tc = c3.selectbox("Category", CATS, key="lab_tc")
    tt = c4.selectbox("Technology level", TECH, index=2, key="lab_tt")
    s1, s2 = st.columns(2)
    tcount = s1.slider("Users", 10, 300, 60, key="lab_tcount")
    tseed = s2.number_input("Seed", 0, 99999, 42, key="lab_tseed")
    tprod = lab.product(tn or "Product", int(tp), tc, tt)
    if st.button("Run product test", type="primary", key="lab_run_t"):
        res = lab.product_test(tprod, tcount, int(tseed))
        k = st.columns(2)
        with k[0]:
            ui.kpi("Purchase intent", f"{res['intent']}", "%")
        with k[1]:
            ui.kpi("Average rating", f"{res['rating']}", " / 5")
        st.markdown("**Insights**")
        ui.bullets(res["insights"])
        a, b, c = st.columns(3)
        a.markdown("**By occupation**")
        a.dataframe(res["by_occupation"], use_container_width=True, hide_index=True)
        b.markdown("**By budget**")
        b.dataframe(res["by_budget"], use_container_width=True, hide_index=True)
        c.markdown("**By price sensitivity**")
        c.dataframe(res["by_sensitivity"], use_container_width=True, hide_index=True)
        with st.expander("Every user's reaction"):
            st.dataframe(res["df"], use_container_width=True, hide_index=True)
    st.subheader("Price sweep")
    prices = st.text_input("Prices to test (comma separated, ₹)", "2000, 3000, 4000, 5000, 7000", key="lab_sweep")
    if st.button("Run price sweep", key="lab_run_sweep"):
        try:
            plist = [int(float(x)) for x in prices.split(",") if x.strip()]
            if not plist or min(plist) <= 0:
                raise ValueError
        except ValueError:
            st.error("Enter positive prices separated by commas.")
        else:
            sweep = lab.price_sweep(tprod, plist, tcount, int(tseed))
            st.dataframe(sweep, use_container_width=True, hide_index=True)
            st.plotly_chart(charts.simple_bar([f"₹{p:,}" for p in sweep["price"]], sweep["purchase_intent"].tolist(),
                                              "Price", "Purchase intent (%)"), use_container_width=True)
