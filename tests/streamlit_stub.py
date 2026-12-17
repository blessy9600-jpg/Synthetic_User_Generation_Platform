"""A tiny stand-in for `streamlit` and `plotly` so every page's own Python code can be executed in a test.

It does NOT check that real Streamlit accepts the calls. It only proves that our page code runs end to end
(imports, data handling, branching) without NameError, KeyError and similar mistakes.
"""
from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock


class Stop(Exception):
    """Raised by st.stop() / st.switch_page() / st.rerun() to end the script run."""


class _Ctx(MagicMock):
    pass


def make_streamlit(inputs: dict | None = None, clicks: tuple = ()):
    """`inputs` maps widget keys to values; `clicks` lists button labels that count as pressed."""
    inputs = inputs or {}
    st = MagicMock(name="streamlit")
    st.session_state = dict(inputs)
    st.calls = []

    def cache_resource(*a, **k):
        if a and callable(a[0]):
            return a[0]
        return lambda f: f
    st.cache_resource = cache_resource

    WIDGETS = ("text_input", "text_area", "selectbox", "checkbox", "button", "form_submit_button",
               "download_button", "number_input", "slider", "multiselect", "date_input", "radio", "toggle")

    def columns(spec, **k):
        n = spec if isinstance(spec, int) else len(spec)
        cols = []
        for _ in range(n):
            col = MagicMock()
            for name in WIDGETS:  # a column's widgets behave like the page-level ones
                if hasattr(st, name) and callable(getattr(st, name)) and name in st.__dict__.get("_real", {}):
                    setattr(col, name, st._real[name])
            cols.append(col)
        return cols
    st.columns = columns

    def widget(kind):
        def fn(label="", *a, key=None, **k):
            st.calls.append((kind, label))
            if key and key in st.session_state:
                return st.session_state[key]
            if kind in ("text_input", "text_area"):
                return ""
            if kind == "checkbox":
                return label in clicks
            if kind == "selectbox":
                opts = a[0] if a else k.get("options", [])
                idx = k.get("index", 0)
                return opts[idx or 0] if opts and idx is not None else None
            return None
        return fn
    for kind in ("text_input", "text_area", "selectbox", "checkbox"):
        setattr(st, kind, widget(kind))

    def number(kind):
        def fn(label="", *a, key=None, **k):
            st.calls.append((kind, label))
            if key and key in st.session_state:
                return st.session_state[key]
            return a[2] if len(a) > 2 else k.get("value", a[0] if a else 0)
        return fn
    st.number_input, st.slider = number("number_input"), number("slider")
    st.multiselect = lambda label="", options=(), key=None, **k: st.session_state.get(key, [])
    st.date_input = lambda label="", value=None, *a, key=None, **k: st.session_state.get(key, value)
    st.radio = lambda label="", options=(), *a, key=None, **k: st.session_state.get(key, (list(options) or [None])[k.get("index", 0) or 0])
    st.chat_input = lambda *a, key=None, **k: st.session_state.get(key)
    st.toggle = lambda label="", *a, key=None, **k: st.session_state.get(key, False)
    st.file_uploader = lambda label="", *a, key=None, **k: st.session_state.get(key)
    st.data_editor = lambda data, *a, key=None, **k: st.session_state.get(key, data)
    st.tabs = lambda labels: [MagicMock() for _ in labels]

    def button(label="", *a, **k):
        st.calls.append(("button", label))
        return label in clicks and not k.get("disabled", False)
    st.button = button

    def form_submit_button(label="", *a, **k):
        st.calls.append(("submit", label))
        return label in clicks
    st.form_submit_button = form_submit_button

    def stop(*a, **k):
        raise Stop()
    st._real = {n: getattr(st, n) for n in ("text_input", "text_area", "selectbox", "checkbox", "button",
                                            "form_submit_button", "number_input", "slider", "multiselect",
                                            "date_input", "radio", "toggle")}
    st.stop = stop
    st.switch_page = stop
    st.rerun = stop
    return st


def make_plotly():
    go = MagicMock(name="plotly.graph_objects")
    plotly = types.ModuleType("plotly")
    plotly.graph_objects = go
    return {"plotly": plotly, "plotly.graph_objects": go}


def install(modules: dict, st):
    modules["streamlit"] = st
    modules.update(make_plotly())
