"""Look and feel: theme CSS, sign-in gate, sidebar, page header and card helpers."""
from __future__ import annotations

from html import escape

import streamlit as st

from config import Config
from services import accounts
from utils import auth, charts, themes
from utils.state import get_ai

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
/*ROOT*/
html, body, [class*="css"], .stMarkdown, button, input, textarea, select { font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif; }
.stApp { background: radial-gradient(900px 380px at 85% -80px, rgba(var(--a2rgb),.16), transparent 70%),
         radial-gradient(800px 360px at 0 -60px, rgba(var(--argb),.18), transparent 70%), var(--bg); background-attachment: fixed; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; max-width: 1220px; }
h1, h2, h3, h4 { letter-spacing: -0.015em; color: var(--ink); }
h2, h3 { font-weight: 700; }
.pp-login-title { text-align:center; margin: 0 0 1rem 0; }
.pp-login-ico { width:54px; height:54px; border-radius:16px; font-size:1.5rem; margin:0 auto; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(135deg, var(--accent), var(--accent2)); box-shadow: 0 10px 26px rgba(var(--argb),.45); }
.pp-login-name { margin:.8rem 0 .25rem 0; font-size:1.15rem; line-height:1.3; letter-spacing:.06em; font-weight:800; color:var(--navy2); }
.pp-login-sub { margin:0; color:var(--muted); font-size:.9rem; }
/* sidebar: custom grouped navigation (the built-in page list is hidden) */
[data-testid="stSidebarNav"], [data-testid="stSidebarNavItems"], [data-testid="stSidebarNavSeparator"] { display: none !important; }
section[data-testid="stSidebar"] { border-right: 0;
  background: radial-gradient(420px 260px at -10% -5%, rgba(var(--a2rgb),.38), transparent 70%),
              radial-gradient(380px 300px at 110% 105%, rgba(var(--a3rgb),.20), transparent 70%),
              linear-gradient(185deg, var(--navy) 0%, var(--navy3) 55%, var(--navy2) 100%); }
section[data-testid="stSidebar"] * { color: var(--sbtext); }
section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] strong, section[data-testid="stSidebar"] b { color: #FFFFFF; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: .6rem; }
section[data-testid="stSidebar"] div[data-testid="stVerticalBlock"] { gap: .25rem; }
.pp-brand { display:flex; align-items:center; gap:11px; margin: 4px 0 0 0; }
.pp-logo { width:40px; height:40px; border-radius:12px; display:grid; place-items:center; font-size:1.2rem;
  background: linear-gradient(135deg, var(--accent), var(--accent2)); box-shadow: 0 6px 18px rgba(var(--argb),.55), inset 0 0 0 1px rgba(255,255,255,.25); }
.pp-brand b { font-size:.82rem; color:#fff; letter-spacing:.04em; line-height:1.25; display:block; font-weight:800; }
.pp-brand small { color:var(--sbmute); font-size:.7rem; line-height:1.3; display:block; margin-top:2px; }
.pp-pulse { display:block; width:100%; height:26px; margin: 8px 0 6px 0; opacity:.95; }
.pp-pulse path { stroke-dasharray: 520; stroke-dashoffset: 520; animation: pppulse 3.2s ease-out forwards; }
@keyframes pppulse { to { stroke-dashoffset: 0; } }
.pp-navhead { display:flex; align-items:center; gap:8px; margin: 10px 2px 2px 2px; font-size:.7rem; font-weight:700; color:var(--navhead); }
.pp-navhead:after { content:""; flex:1; height:1px; background: linear-gradient(90deg, rgba(var(--a3rgb),.45), transparent); }
section[data-testid="stSidebar"] div[data-testid="stExpander"] { border: 1px solid rgba(255,255,255,.09); border-radius: 14px;
  background: rgba(255,255,255,.045); backdrop-filter: blur(4px); margin-bottom: .1rem; transition: border-color .2s ease, background .2s ease; }
section[data-testid="stSidebar"] div[data-testid="stExpander"]:hover { border-color: rgba(var(--a3rgb),.45); background: rgba(255,255,255,.07); }
section[data-testid="stSidebar"] div[data-testid="stExpander"] summary { padding: .5rem .8rem; font-weight: 700; color:#fff; }
section[data-testid="stSidebar"] div[data-testid="stExpander"] summary p { font-weight: 700; color:#fff; font-size:.93rem; }
section[data-testid="stSidebar"] div[data-testid="stExpander"] [data-testid="stExpanderDetails"] { padding: 0 .45rem .5rem .45rem; }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] { background: transparent; border: 0; border-radius: 10px;
  padding: .38rem .65rem; margin: 1px 0; position: relative; transition: background .18s ease, transform .18s ease; }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] p { font-size: .9rem; color: var(--sbsub); font-weight: 500; }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover { background: rgba(255,255,255,.09); transform: translateX(3px); }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover p { color: #fff; }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] {
  background: linear-gradient(90deg, rgba(var(--argb),.55), rgba(var(--a2rgb),.42)); box-shadow: 0 4px 16px rgba(var(--argb),.35); }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"]:before { content:""; position:absolute; left:-6px; top:20%;
  height:60%; width:4px; border-radius:4px; background: var(--accent3); box-shadow: 0 0 10px var(--accent3); }
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] p { color:#fff; font-weight:700; }
.pp-userchip { display:flex; align-items:center; gap:10px; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.12);
  border-radius: 14px; padding: 9px 11px; margin: 10px 0 6px 0; }
.pp-userchip .av { flex:0 0 auto; width:36px; height:36px; border-radius:50%; display:grid; place-items:center; font-weight:800; color:#fff;
  background: linear-gradient(135deg, var(--accent3), var(--accent2)); }
.pp-userchip b { display:block; font-size:.9rem; line-height:1.2; } .pp-userchip span.role { font-size:.7rem; font-weight:700; padding:1px 8px;
  border-radius:999px; background: rgba(255,255,255,.14); }
.pp-userchip span.role.admin { background: rgba(var(--a2rgb),.55); } .pp-userchip span.role.analyst { background: rgba(var(--argb),.55); }
.pp-mode { display:flex; align-items:center; gap:8px; font-size:.78rem; margin: 4px 2px; }
.pp-mode i { width:9px; height:9px; border-radius:50%; display:inline-block; }
.pp-mode i.on { background:#34D399; box-shadow:0 0 10px #34D399; } .pp-mode i.off { background:#FBBF24; box-shadow:0 0 10px #FBBF24; }
section[data-testid="stSidebar"] button { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.28); color: #fff; border-radius: 10px; }
section[data-testid="stSidebar"] button:hover { border-color: var(--accent3); }
/* page header */
.pp-header { display: flex; align-items: center; gap: 14px; margin: 0 0 20px 0; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
.pp-header .ico { font-size: 1.6rem; background: #fff; border: 1px solid var(--line); border-radius: 14px; width: 50px; height: 50px;
  display: grid; place-items: center; box-shadow: 0 4px 12px rgba(var(--n2rgb),.08); }
.pp-header h1 { margin: 0; font-size: 1.7rem; font-weight: 800; line-height: 1.2; }
.pp-header p { margin: 2px 0 0 0; color: var(--muted); font-size: .96rem; }
.pp-crumb { color: var(--crumb); font-size: .78rem; margin-bottom: 2px; }
/* hero (animated gradient) */
@keyframes ppflow { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
.pp-hero { background: linear-gradient(120deg, var(--navy), var(--navy2), var(--deep), var(--accent2), var(--navy2)); background-size: 320% 320%;
  animation: ppflow 16s ease infinite; color: #fff; border-radius: 22px; padding: 46px 44px; margin-bottom: 22px;
  box-shadow: 0 18px 40px rgba(var(--n2rgb),.28); position: relative; overflow: hidden; }
.pp-hero:after { content:""; position:absolute; right:-80px; top:-80px; width:300px; height:300px; border-radius:50%;
  background: radial-gradient(circle, rgba(var(--a3rgb),.35), transparent 65%); }
.pp-hero .tag { display:inline-block; font-size:.82rem; font-weight:600; color:var(--sbtext); background:rgba(255,255,255,.1);
  border:1px solid rgba(255,255,255,.18); padding:5px 12px; border-radius:999px; margin-bottom:16px; }
.pp-hero h1 { color: #fff; font-size: 2.7rem; margin: 0 0 12px 0; font-weight: 800; line-height: 1.12; max-width: 640px; }
.pp-hero p { color: var(--sbtext); font-size: 1.08rem; max-width: 620px; margin: 0; line-height: 1.55; }
.pp-herogrid { display:grid; grid-template-columns: 1.25fr 1fr; gap: 34px; align-items:center; position:relative; z-index:1; }
@media (max-width: 900px) { .pp-herogrid { grid-template-columns: 1fr; } }
.pp-demo { background: rgba(255,255,255,.96); border-radius: 18px; padding: 20px 22px; color: var(--ink);
  box-shadow: 0 14px 34px rgba(16,24,40,.35); }
.pp-demo .lab { font-size:.72rem; font-weight:700; color: var(--muted); }
.pp-demo .big { font-size: 2.5rem; font-weight: 800; line-height: 1.1; }
.pp-bar { height: 10px; border-radius: 999px; display:flex; overflow:hidden; background:var(--bar); margin: 8px 0 6px 0; }
.pp-bar i { display:block; height:100%; }
/* cards */
.pp-card { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 18px 20px; height: 100%;
  box-shadow: 0 1px 3px rgba(var(--n2rgb),.05); transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease; }
.pp-card:hover { transform: translateY(-3px); box-shadow: 0 12px 26px rgba(var(--n2rgb),.12); border-color: var(--lineh); }
.pp-card .ic { width:40px; height:40px; border-radius:11px; display:grid; place-items:center; font-size:1.2rem; margin-bottom:10px;
  background: linear-gradient(135deg, rgba(var(--argb),.14), rgba(var(--a2rgb),.16)); }
.pp-card h4 { margin: 0 0 6px 0; font-size: 1rem; font-weight: 700; }
.pp-card p { margin: 0; color: var(--muted); font-size: .92rem; line-height: 1.5; }
.pp-kpi { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px 16px; height: 100%;
  box-shadow: 0 1px 3px rgba(var(--n2rgb),.05); display:flex; gap:12px; align-items:flex-start; transition: transform .2s ease, box-shadow .2s ease; }
.pp-kpi:hover { transform: translateY(-2px); box-shadow: 0 10px 22px rgba(var(--n2rgb),.1); }
.pp-kpi .ic { flex:0 0 auto; width:42px; height:42px; border-radius:12px; display:grid; place-items:center; font-size:1.25rem;
  background: linear-gradient(135deg, rgba(var(--argb),.16), rgba(var(--a2rgb),.18)); }
.pp-kpi .k { color: var(--muted); font-size: .78rem; font-weight: 600; }
.pp-kpi .v { color: var(--ink); font-size: 1.7rem; font-weight: 800; line-height: 1.2; }
.pp-kpi .v span { color: var(--muted); font-size: .92rem; font-weight: 600; }
.pp-kpi .s { color: var(--muted); font-size: .76rem; margin-top: 1px; }
.pp-up { color: var(--ok); font-weight: 700; } .pp-down { color: var(--bad); font-weight: 700; }
.pp-badge { display: inline-block; padding: 5px 14px; border-radius: 999px; font-weight: 700; font-size: .98rem; }
.pp-ok { background: #DDF5EA; color: #0E7552; } .pp-warn { background: #FFF0D6; color: #A25E00; }
.pp-bad { background: #FFE3EC; color: #BB2150; } .pp-info { background: var(--tint); color: var(--tinttext); }
.pp-note { background: #fff; border: 1px solid var(--line); border-left: 4px solid var(--violet); border-radius: 10px;
  padding: 10px 14px; color: var(--ink); font-size: .88rem; margin: 6px 0 14px 0; }
.pp-muted { color: var(--muted); font-size: .9rem; }
.pp-chip { display:inline-block; padding:6px 13px; margin:0 8px 8px 0; border-radius:999px; background:#fff; border:1px solid var(--line);
  font-size:.86rem; font-weight:600; color:var(--navy2); transition: transform .15s ease, border-color .15s ease; }
.pp-chip:hover { transform: translateY(-2px); border-color: var(--blue); }
.pp-tag { display:inline-block; font-size:.7rem; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:6px; vertical-align:middle; }
.pp-tag.you { background:var(--tint); color:var(--tinttext); } .pp-tag.ai { background:var(--tint); color:var(--tinttext); }
.pp-swot { border-radius: 14px; padding: 16px 18px; height: 100%; border: 1px solid var(--line); background:#fff; border-top: 5px solid var(--blue); }
.pp-swot h4 { margin: 0 0 8px 0; } .pp-swot ul { margin: 0; padding-left: 18px; color: var(--text2); font-size:.92rem; line-height:1.55; }
.pp-swot.s { border-top-color: var(--ok); } .pp-swot.w { border-top-color: var(--warn); }
.pp-swot.o { border-top-color: var(--blue); } .pp-swot.t { border-top-color: var(--bad); }
.pp-pgrid { display:grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap:18px; align-items:stretch; margin-bottom:10px; }
.pp-persona { background:#fff; border:1px solid var(--line); border-radius:16px; padding:18px 20px; display:flex; flex-direction:column; gap:12px;
  transition: transform .2s ease, box-shadow .2s ease; }
.pp-persona:hover { transform: translateY(-3px); box-shadow: 0 12px 26px rgba(var(--n2rgb),.12); }
.pp-persona .top { display:flex; gap:12px; align-items:center; padding-bottom:12px; border-bottom:1px solid var(--line); }
.pp-persona .av { width:48px; height:48px; flex:none; border-radius:50%; display:grid; place-items:center; color:#fff; font-weight:800; font-size:1.15rem;
  background: linear-gradient(135deg, var(--blue), var(--violet)); }
.pp-persona h4 { margin:0; font-size:1.05rem; line-height:1.25; } .pp-persona .meta { color:var(--muted); font-size:.82rem; margin-top:2px; }
.pp-persona .lb { font-size:.74rem; font-weight:700; color:var(--muted); letter-spacing:.02em; margin-bottom:3px; }
.pp-persona p { margin:0; font-size:.9rem; line-height:1.5; color:var(--text2); }
.pp-persona ul { margin:0; padding-left:18px; font-size:.9rem; line-height:1.5; color:var(--text2); }
.pp-foot { margin-top: 34px; padding: 22px 8px 6px 8px; border-top: 1px solid var(--line); color: var(--muted); font-size: .84rem; text-align:center; }
/* streamlit widgets */
div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 8px; }
div[data-testid="stVerticalBlockBorderWrapper"] { background: #fff; border-radius: 14px; }
div[data-testid="stForm"] { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 18px; }
div.stButton > button, div.stDownloadButton > button, div[data-testid="stFormSubmitButton"] > button {
  border-radius: 10px; font-weight: 600; padding: .5rem 1.2rem; transition: transform .15s ease, box-shadow .15s ease; }
div.stButton > button:hover, div.stDownloadButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-1px); box-shadow: 0 6px 16px rgba(var(--argb),.25); }
div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button[kind="primary"],
div.stDownloadButton > button[kind="primary"] { background: linear-gradient(135deg, var(--accent), var(--accent2)); border: 0; color: #fff; }
a[data-testid="stPageLink-NavLink"] { background:#fff; border:1px solid var(--line); border-radius:10px; transition: transform .15s ease, border-color .15s ease; }
a[data-testid="stPageLink-NavLink"]:hover { transform: translateY(-2px); border-color: var(--blue); }
button[data-baseweb="tab"] { font-weight: 600; }
@media (max-width: 760px) { .pp-hero { padding: 28px 22px; } .pp-hero h1 { font-size: 1.9rem; } }
@media (prefers-reduced-motion: reduce) { .pp-hero { animation: none; } .pp-pulse path { animation: none; stroke-dashoffset: 0; } .pp-card, .pp-kpi, .pp-persona, .pp-chip { transition: none; } }
</style>
"""

DISCLAIMER = ("Simulated analysis. The customers are fictional personas, not surveyed people, and the figures are "
              "not statistically validated market research.")
VERDICT_CLASS = {"Promising Product": "pp-ok", "Needs Improvement": "pp-warn", "High Risk": "pp-bad"}
STATUS_CLASS = {"Draft": "pp-info", "In review": "pp-warn", "Approved": "pp-ok", "Rejected": "pp-bad",
                "Launched": "pp-ok"}


# Navigation, grouped by what the person is doing. Each entry: (file, label, icon). Labels equal the page's setup() title.
NAV = [
    ("Start", "🏠", [("app.py", "Home", "🏠"), ("pages/1_Dashboard.py", "Dashboard", "📊")]),
    ("Analyse", "🔬", [("pages/2_Product_Analysis.py", "Product Analysis", "🚀"),
                       ("pages/3_Batch_Analysis.py", "Batch Analysis", "📦"),
                       ("pages/4_Customer_Insights.py", "Customer Insights", "💬"),
                       ("pages/7_Persona_Generator.py", "Persona Generator", "👥"),
                       ("pages/5_Product_Insights.py", "Product Insights", "💡")]),
    ("Strategy", "🧭", [("pages/6_Market_Readiness.py", "Market Readiness", "🧭"),
                        ("pages/10_SWOT_Analysis.py", "SWOT Analysis", "🧩"),
                        ("pages/8_Competitor_Intelligence.py", "Competitor Intelligence", "🏁"),
                        ("pages/9_Smart_Pricing.py", "Smart Pricing", "💰"),
                        ("pages/13_What_If_Simulator.py", "What-If Simulator", "🎛️"),
                        ("pages/12_Launch_Simulator.py", "Launch Simulator", "🚀"),
                        ("pages/14_Business_Case.py", "Business Case", "💼"),
                        ("pages/11_AI_Assistant.py", "AI Assistant", "🤖")]),
    ("Decide and share", "📁", [("pages/15_Product_Comparison.py", "Product Comparison", "⚖️"),
                                ("pages/16_Analysis_History.py", "Analysis History", "🗂️"),
                                ("pages/17_Report_Download.py", "Report Download", "📄")]),
    ("Lab", "🧪", [("pages/18_Synthetic_Users.py", "Synthetic Users", "👥"),
                   ("pages/19_Module_Lab.py", "Module Lab", "🧪")]),
    ("Account", "👤", [("pages/21_My_Account.py", "My Account", "🙍"), ("pages/20_Admin.py", "Admin", "🛡️")]),
]
ADMIN_ONLY = {"pages/20_Admin.py"}
PULSE = ('<svg class="pp-pulse" viewBox="0 0 260 26" preserveAspectRatio="none" aria-hidden="true"><defs>'
         '<linearGradient id="ppg" x1="0" x2="1"><stop offset="0" style="stop-color:var(--accent3)"/><stop offset="1" style="stop-color:var(--accent2)"/>'
         '</linearGradient></defs><path d="M0 14 H70 L82 14 L92 3 L106 24 L118 8 L126 14 H260" fill="none" stroke="url(#ppg)" '
         'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def nav_section_of(title: str) -> str:
    """The category a page belongs to (used to open that category in the sidebar)."""
    return next((name for name, _, items in NAV if any(label == title for _, label, _ in items)), "")


def _sidebar(user: dict, current: str, ai) -> None:
    st.markdown(f'<div class="pp-brand"><div class="pp-logo">📈</div><div><b>{escape(Config.APP_NAME)}</b>'
                f'<small>Product market validation</small></div></div>{PULSE}', unsafe_allow_html=True)
    open_section = nav_section_of(current)
    for name, icon, items in NAV:
        visible = [i for i in items if i[0] not in ADMIN_ONLY or user["role"] == "admin"]
        with st.expander(f"{icon}  {name}", expanded=(name == open_section)):
            for path, label, ic in visible:
                st.page_link(path, label=label, icon=ic)
    who = user.get("full_name") or user["username"]
    st.markdown(f'<div class="pp-userchip"><div class="av">{escape(who[:1].upper())}</div><div><b>{escape(who)}</b>'
                f'<span class="role {escape(user["role"])}">{escape(user["role"])}</span></div></div>', unsafe_allow_html=True)
    if Config.AUTH_ENABLED and st.button("Sign out", key="signout"):
        auth.sign_out()
        st.rerun()
    _theme_picker(user)
    st.markdown(f'<div class="pp-mode"><i class="{"on" if ai.live else "off"}"></i>{escape(ai.mode_label)}</div>',
                unsafe_allow_html=True)
    if not ai.live and ai.note:
        st.caption(ai.note)
    st.caption("Results come from simulated customers, not real surveys.")


def _apply_theme() -> None:
    """Pick the theme (saved choice for the signed-in user, else this session's, else the default) and inject the CSS."""
    me = auth.current_user()
    who = me["username"] if me else ""
    if who and st.session_state.get("theme_user") != who:
        saved = accounts.get_theme(Config.DATABASE, who)
        st.session_state["theme_user"] = who
        if saved in themes.THEMES:
            st.session_state["theme"] = saved
    name = st.session_state.get("theme", themes.DEFAULT_THEME)
    if name not in themes.THEMES:
        name = st.session_state["theme"] = themes.DEFAULT_THEME
    charts.apply_theme(themes.get(name))
    st.markdown(CSS.replace("/*ROOT*/", themes.root_css(name), 1), unsafe_allow_html=True)


def _theme_picker(user: dict) -> None:
    def changed() -> None:
        st.session_state["theme"] = st.session_state["theme_pick"]
        accounts.set_theme(Config.DATABASE, user["username"], st.session_state["theme"])
    names = themes.names()
    current = st.session_state.get("theme", themes.DEFAULT_THEME)
    st.selectbox("Colour theme", names, index=names.index(current) if current in names else 0,
                 key="theme_pick", on_change=changed)


def setup(title: str, icon: str = "📈", permission: str | None = None) -> dict:
    """Call first on every page: page config, theme, sign-in gate, role check and sidebar. Returns the user."""
    st.set_page_config(page_title=f"{title} · {Config.APP_NAME}", page_icon=icon, layout="wide",
                       initial_sidebar_state="expanded")
    _apply_theme()
    user = auth.gate()
    if permission:
        auth.require(permission)
    ai = get_ai()
    with st.sidebar:
        _sidebar(user, title, ai)
    return user


def header(title: str, subtitle: str = "", icon: str = "📈", section: str = "") -> None:
    crumb = f'<div class="pp-crumb">{escape(Config.APP_NAME)}{" / " + escape(section) if section else ""}</div>'
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="pp-header"><div class="ico">{icon}</div><div>{crumb}<h1>{escape(title)}</h1>{sub}</div></div>',
                unsafe_allow_html=True)


def hero(title: str, text: str, tag: str = "", side_html: str = "") -> None:
    """Hero banner. `side_html` must already be escaped by the caller."""
    chip = f'<span class="tag">{escape(tag)}</span><br>' if tag else ""
    main = f'<div>{chip}<h1>{escape(title)}</h1><p>{escape(text)}</p></div>'
    body = f'<div class="pp-herogrid">{main}<div>{side_html}</div></div>' if side_html else main
    st.markdown(f'<div class="pp-hero">{body}</div>', unsafe_allow_html=True)


def card(title: str, text: str, icon: str = "") -> None:
    ic = f'<div class="ic">{icon}</div>' if icon else ""
    st.markdown(f'<div class="pp-card">{ic}<h4>{escape(title)}</h4><p>{escape(text)}</p></div>', unsafe_allow_html=True)


def kpi(label: str, value, suffix: str = "", icon: str = "", sub: str = "", trend: float | None = None,
        help: str = "", good_when_up: bool = True) -> None:
    """A metric card. `help` becomes a tooltip; `trend` is a number change shown as an arrow when given."""
    ic = f'<div class="ic">{icon}</div>' if icon else ""
    t = ""
    if trend is not None and trend != 0:
        up = trend > 0
        cls = "pp-up" if up == good_when_up else "pp-down"
        t = f' <span class="{cls}">{"▲" if up else "▼"} {abs(trend):g}</span>'
    s = f'<div class="s">{escape(sub)}{t}</div>' if (sub or t) else ""
    tip = f' title="{escape(help, quote=True)}"' if help else ""
    mark = " ⓘ" if help else ""
    st.markdown(f'<div class="pp-kpi"{tip}>{ic}<div><div class="k">{escape(label)}{mark}</div>'
                f'<div class="v">{escape(str(value))}<span>{escape(suffix)}</span></div>{s}</div></div>',
                unsafe_allow_html=True)


def tag(source: str) -> str:
    """Small label that tells the reader where a line came from."""
    return ('<span class="pp-tag you">You entered</span>' if source == "you"
            else '<span class="pp-tag ai">AI suggestion</span>')


def tagged_list(items: list) -> None:
    for i in items:
        st.markdown(f"{tag(i['source'])} {escape(i['text'])}", unsafe_allow_html=True)


def swot_card(kind: str, title: str, items: list) -> None:
    lis = "".join(f"<li>{escape(str(i))}</li>" for i in items)
    st.markdown(f'<div class="pp-swot {kind}"><h4>{escape(title)}</h4><ul>{lis}</ul></div>', unsafe_allow_html=True)


def _persona_html(p: dict) -> str:
    def li(items):
        return "".join(f"<li>{escape(str(i))}</li>" for i in items)
    tone = {"High": "pp-ok", "Medium": "pp-warn", "Low": "pp-bad"}.get(p["purchase_interest"], "pp-info")
    return (
        f'<div class="pp-persona"><div class="top"><div class="av">{escape(p["name"][:1])}</div><div><h4>{escape(p["name"])}</h4>'
        f'<div class="meta">{escape(str(p["age"]))} years · {escape(p["occupation"])} · {escape(p["city"])}</div></div></div>'
        f'<div><span class="pp-badge {tone}" style="font-size:.78rem;padding:3px 10px">'
        f'{escape(p["purchase_interest"])} purchase interest</span></div>'
        f'<div><div class="lb">Shopping preferences</div><p>{escape(p["shopping"])}</p></div>'
        f'<div><div class="lb">Main expectation</div><p>“{escape(p["expectation"])}”</p></div>'
        f'<div><div class="lb">Purchase motivations</div><ul>{li(p["motivations"][:3])}</ul></div>'
        f'<div><div class="lb">Potential concerns</div><ul>{li(p["concerns"][:3])}</ul></div>'
        f'<div><div class="lb">Product feedback</div><p>{escape(p["feedback"])}</p></div></div>')


def persona_grid(cards: list) -> None:
    """Persona cards in an even grid: every card in a row has the same height and the same section order."""
    st.markdown('<div class="pp-pgrid">' + "".join(_persona_html(p) for p in cards) + "</div>", unsafe_allow_html=True)


def persona_card(p: dict) -> None:
    persona_grid([p])


def chips(items: list) -> None:
    st.markdown("".join(f'<span class="pp-chip">{escape(i)}</span>' for i in items), unsafe_allow_html=True)


def footer() -> None:
    st.markdown(f'<div class="pp-foot"><b>{escape(Config.APP_NAME)}</b> · {escape(Config.TAGLINE)}<br>'
                'Results come from simulated customers and are not real market research · Infosys internship project · '
                'Built on the Synthetic User Platform (Modules 1–10)</div>', unsafe_allow_html=True)


def badge(verdict: str, cls: str | None = None) -> None:
    st.markdown(f'<span class="pp-badge {cls or VERDICT_CLASS.get(verdict, "pp-warn")}">{escape(verdict)}</span>',
                unsafe_allow_html=True)


def status_badge(status: str) -> None:
    badge(status, STATUS_CLASS.get(status, "pp-info"))


def note(text: str = DISCLAIMER) -> None:
    st.markdown(f'<div class="pp-note"><b>Simulated analysis.</b> {escape(text)}</div>', unsafe_allow_html=True)


def bullets(items: list) -> None:
    for i in items:
        st.markdown(f"- {i}")
