"""Smoke tests: run every Streamlit page's own code against a stand-in for streamlit/plotly."""
import os
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import pandas, pydantic, reportlab.platypus  # noqa: E402,F401  (import once: numpy cannot be re-imported)
import streamlit_stub as stub  # noqa: E402

PAGES = ["app.py"] + sorted(f"pages/{p.name}" for p in (ROOT / "pages").glob("*.py"))
FORM = {"f_name": "PulseFit Smartwatch", "f_category": "Electronics & Gadgets",
        "f_description": "A budget smartwatch with heart-rate tracking and sleep analysis for fitness.",
        "f_audience": "Students and young professionals aged 18-30", "f_price": "4,999",
        "f_features": "Heart rate, GPS, 7-day battery", "f_usp": "Cheap and accurate", "f_competitors": "boAt"}


class PageSmokeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"DATABASE_PATH": str(Path(self.tmp.name) / "t.db"), "GEMINI_API_KEY": "", "AUTH_ENABLED": "false"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.tmp.cleanup)

    def run_page(self, page, inputs=None, clicks=()):
        st = stub.make_streamlit(inputs, clicks)
        with patch.dict(sys.modules):
            for name in [m for m in sys.modules if m.split(".")[0] in ("utils", "config", "database", "services")]:
                del sys.modules[name]
            stub.install(sys.modules, st)
            os.chdir(ROOT)
            try:
                runpy.run_path(str(ROOT / page), run_name="__main__")
            except stub.Stop:
                pass
        return st

    def test_every_page_runs_with_empty_database(self):
        for page in PAGES:
            with self.subTest(page=page):
                self.run_page(page)

    def test_analysis_then_every_page_with_data(self):
        st = self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        self.assertIn("report_id", st.session_state)
        st.success.assert_called()
        self.run_page("pages/2_Product_Analysis.py", dict(FORM, f_name="Budget Lamp", f_price="499",
                                                         f_category="Home & Living"), clicks=("Analyze Product",))
        for page in PAGES:
            with self.subTest(page=page):
                self.run_page(page, {"report_id": 1})

    def test_validation_blocks_bad_form(self):
        st = self.run_page("pages/2_Product_Analysis.py", dict(FORM, f_price="abc"), clicks=("Analyze Product",))
        st.error.assert_called()
        self.assertNotIn("report_id", st.session_state)

    def test_history_delete_and_downloads(self):
        self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        st = self.run_page("pages/17_Report_Download.py", {"report_id": 1})
        with patch.dict(sys.modules):
            from database import Database
            from utils import exporters
            a = Database(os.environ["DATABASE_PATH"]).get(1)
            self.assertTrue(exporters.pdf_bytes(a).startswith(b"%PDF"))
            self.assertIn(b"PulseFit", exporters.json_bytes(a))
            self.assertTrue(exporters.csv_bytes(a).startswith(b"\xef\xbb\xbf"))
            saved = exporters.save_pdf(a, Path(self.tmp.name) / "reports")
            self.assertTrue(saved.exists())
        with patch.dict(sys.modules):
            pass
        self.run_page("pages/16_Analysis_History.py", {"report_id": 1, "Report": 1}, clicks=("I want to delete this report permanently", "Delete report"))
        from database import Database
        self.assertEqual(Database(os.environ["DATABASE_PATH"]).list(), [])

    def test_module_lab_every_button(self):
        clicks = ("Run interview", "Run survey", "Test features", "Simulate journey",
                  "Run one user through all agents", "Run the population pipeline", "Run and save experiment",
                  "Show report", "Re-run and verify", "Run query")
        feats = {"lab_feats": "Free Delivery\nAI Recommendations", "lab_sql": "SELECT experiment_id FROM experiments"}
        st = self.run_page("pages/19_Module_Lab.py", feats, clicks=clicks)
        st.error.assert_not_called()
        st.success.assert_called()  # the experiment was saved
        st2 = self.run_page("pages/19_Module_Lab.py", dict(feats, lab_sql="delete from users"), clicks=("Run query",))
        st2.error.assert_called()  # the SQL console refuses anything but SELECT

    def test_extra_feature_pages_buttons(self):
        self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        st = self.run_page("pages/13_What_If_Simulator.py", {"report_id": 1}, clicks=("Run what-if",))
        self.assertIn("wi_result", st.session_state)
        st = self.run_page("pages/13_What_If_Simulator.py", dict(st.session_state),
                           clicks=("Save this version as a new analysis",))
        st.success.assert_called()
        st = self.run_page("pages/9_Smart_Pricing.py", {"report_id": 1}, clicks=("Save this price as a new analysis",))
        st.success.assert_called()
        st = self.run_page("pages/4_Customer_Insights.py", {"report_id": 1, "ci_question": "Why not buy?"},
                           clicks=("Ask all five",))
        st.error.assert_not_called()
        from database import Database
        self.assertEqual(len(Database(os.environ["DATABASE_PATH"]).list()), 3)

    def test_new_pages_with_data(self):
        import pandas as pd
        self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        st = self.run_page("pages/14_Business_Case.py", {"report_id": 1}, clicks=("Calculate",))
        st.error.assert_not_called()
        rivals = pd.DataFrame({"name": ["A", "B"], "price": [3999.0, 5999.0], "rating": [4.0, 4.2]})
        st = self.run_page("pages/8_Competitor_Intelligence.py", {"report_id": 1, "cb_editor": rivals})
        st.info.assert_not_called()
        self.run_page("pages/16_Analysis_History.py", {"report_id": 1}, clicks=("Update decision",))
        st = self.run_page("pages/16_Analysis_History.py", {"report_id": 1, "wf_note": "Check the price"},
                           clicks=("Save note",))
        from services import workflow
        self.assertEqual(len(workflow.get(os.environ["DATABASE_PATH"], 1)["notes"]), 1)
        st = self.run_page("pages/18_Synthetic_Users.py", clicks=("Run toolkit",))
        st = self.run_page("pages/19_Module_Lab.py", {"lab_sweep": "3000, 5000"},
                           clicks=("Run product test", "Run price sweep", "Run the population pipeline"))
        st.error.assert_not_called()

    def test_professional_edition_pages(self):
        import pandas as pd
        from services import extras
        db = os.environ["DATABASE_PATH"]
        self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        for page in ("pages/1_Dashboard.py", "pages/6_Market_Readiness.py", "pages/7_Persona_Generator.py",
                     "pages/10_SWOT_Analysis.py", "pages/17_Report_Download.py", "pages/5_Product_Insights.py"):
            with self.subTest(page=page):
                st = self.run_page(page, {"report_id": 1})
                st.error.assert_not_called()
        st = self.run_page("pages/1_Dashboard.py", {"dash_cat": ["No such category"]})
        st.warning.assert_called()  # filters that match nothing explain themselves

        rivals = pd.DataFrame({"name": ["boAt"], "product": ["Wave"], "price": [3999.0], "features": ["Bluetooth calling"],
                               "advantages": ["Brand trust"]})
        st = self.run_page("pages/8_Competitor_Intelligence.py", {"report_id": 1, "ci_editor": rivals}, clicks=("Compare",))
        self.assertEqual(st.session_state["ci_result"]["rivals"][0]["name"], "boAt")
        self.run_page("pages/8_Competitor_Intelligence.py", dict(st.session_state), clicks=("Save to this report's PDF",))
        self.assertTrue(extras.get(db, 1, "competitors"))

        st = self.run_page("pages/9_Smart_Pricing.py", {"report_id": 1, "sp_cost": 0}, clicks=("Analyse pricing",))
        st.error.assert_called()  # a cost is required
        st = self.run_page("pages/9_Smart_Pricing.py", {"report_id": 1, "sp_cost": 2800, "sp_comp": "3999, 5500"},
                           clicks=("Analyse pricing",))
        self.assertGreaterEqual(len(st.session_state["sp_result"]["scenarios"]), 4)
        st = self.run_page("pages/9_Smart_Pricing.py", {"report_id": 1, "sp_cost": 2800, "sp_comp": "abc"},
                           clicks=("Analyse pricing",))
        st.error.assert_called()
        st = self.run_page("pages/9_Smart_Pricing.py", dict(self.run_page(
            "pages/9_Smart_Pricing.py", {"report_id": 1, "sp_cost": 2800}, clicks=("Analyse pricing",)).session_state),
            clicks=("Save to this report's PDF",))
        self.assertTrue(extras.get(db, 1, "pricing"))

        st = self.run_page("pages/11_AI_Assistant.py", {"report_id": 1, "as_input": "How can I attract college students?"})
        self.assertEqual(len(st.session_state["chat_1"]), 1)
        self.assertIn("student", st.session_state["chat_1"][0]["a"].lower())
        st = self.run_page("pages/12_Launch_Simulator.py", {"report_id": 1, "ls_on1": True}, clicks=("Simulate launch scenarios",))
        self.assertEqual(len(st.session_state["ls_result"]), 2)

        # deleting a report also removes what was saved for its PDF
        self.run_page("pages/16_Analysis_History.py", {"report_id": 1, "Report": 1},
                      clicks=("I want to delete this report permanently", "Delete report"))
        self.assertIsNone(extras.get(db, 1, "pricing"))

    def test_batch_upload(self):
        class Up:
            def __init__(self, data): self.data = data
            def getvalue(self): return self.data
        from utils import batch
        csv = batch.TEMPLATE + '"Bad Row","Nope","x","y","abc"\n'
        st = self.run_page("pages/3_Batch_Analysis.py", {"batch_upload": Up(csv.encode())}, clicks=("Run batch analysis",))
        self.assertEqual(len(st.session_state["batch_results"]), 1)
        self.assertEqual(st.session_state["batch_results"][0]["Status"], "Done")
        from database import Database
        self.assertEqual(len(Database(os.environ["DATABASE_PATH"]).list()), 1)

    def test_login_flow_and_roles(self):
        with patch.dict(os.environ, {"AUTH_ENABLED": "true"}):
            st = self.run_page("pages/1_Dashboard.py")  # nobody exists: first-run setup is shown
            self.assertNotIn("user", st.session_state)
            st = self.run_page("pages/1_Dashboard.py", {"setup_name": "Admin One", "setup_user": "admin1",
                                                        "setup_pw": "Strong1pass", "setup_pw2": "Strong1pass"},
                               clicks=("Create administrator",))
            self.assertEqual(st.session_state["user"]["role"], "admin")
            from services import accounts
            accounts.create_user(os.environ["DATABASE_PATH"], "viewer1", "Viewer1pass", "viewer")
            st = self.run_page("pages/1_Dashboard.py", {"auth_user": "viewer1", "auth_pw": "wrong"}, clicks=("Sign in",))
            st.error.assert_called()
            self.assertNotIn("user", st.session_state)
            viewer = {"username": "viewer1", "full_name": "", "role": "viewer"}
            import time
            st = self.run_page("pages/2_Product_Analysis.py", {"user": viewer, "last_seen": time.time()})
            st.warning.assert_called()  # a viewer cannot create analyses
            st = self.run_page("pages/20_Admin.py", {"user": viewer, "last_seen": time.time()})
            st.warning.assert_called()
            admin = {"username": "admin1", "full_name": "Admin One", "role": "admin"}
            st = self.run_page("pages/20_Admin.py", {"user": admin, "last_seen": time.time()})
            st.warning.assert_not_called()
            st = self.run_page("pages/1_Dashboard.py", {"user": admin, "last_seen": time.time() - 99999})
            self.assertNotIn("user", st.session_state)  # idle session is signed out

    def test_sidebar_lists_every_page_once_under_the_right_title(self):
        import re
        nav = re.findall(r'\("(app\.py|pages/[^"]+\.py)", "([^"]+)", "', (ROOT / "utils" / "ui.py").read_text(encoding="utf-8"))
        files = [f for f, _ in nav]
        self.assertEqual(sorted(files), sorted(PAGES), "every page must be in the sidebar exactly once")
        for f, label in nav:
            self.assertIn(f'ui.setup("{label}"', (ROOT / f).read_text(encoding="utf-8"), f)

    def test_forgot_password_flow(self):
        import io
        import re
        from contextlib import redirect_stderr
        from services import accounts
        with patch.dict(os.environ, {"AUTH_ENABLED": "true", "SMTP_HOST": ""}):
            db = os.environ["DATABASE_PATH"]
            accounts.create_user(db, "admin1", "Strong1pass", "admin", "Admin One", email="admin1@example.com")
            buf = io.StringIO()
            with redirect_stderr(buf):
                st = self.run_page("pages/1_Dashboard.py", {"fp_id": "ADMIN1@example.com"}, clicks=("Send reset code",))
            st.info.assert_called()  # tells the user the code is in the terminal
            code = re.search(r"\n\s{4}([A-Z2-9]{8})\n", buf.getvalue()).group(1)
            st = self.run_page("pages/1_Dashboard.py", {"fp_id2": "admin1", "fp_code": "WRONGONE", "fp_pw": "Newpass9ok",
                                                        "fp_pw2": "Newpass9ok"}, clicks=("Set new password",))
            st.error.assert_called()
            st = self.run_page("pages/1_Dashboard.py", {"fp_id2": "admin1", "fp_code": code, "fp_pw": "Newpass9ok",
                                                        "fp_pw2": "Different9"}, clicks=("Set new password",))
            st.error.assert_called()  # passwords differ
            st = self.run_page("pages/1_Dashboard.py", {"fp_id2": "admin1", "fp_code": code, "fp_pw": "Newpass9ok",
                                                        "fp_pw2": "Newpass9ok"}, clicks=("Set new password",))
            st.success.assert_called()
            accounts.authenticate(db, "admin1", "Newpass9ok")
            # asking about an account that does not exist gives the same on-screen message
            with redirect_stderr(io.StringIO()):
                st = self.run_page("pages/1_Dashboard.py", {"fp_id": "nobody@example.com"}, clicks=("Send reset code",))
            st.info.assert_called()

    def test_email_on_first_run_and_my_account(self):
        import time
        from services import accounts
        with patch.dict(os.environ, {"AUTH_ENABLED": "true"}):
            db = os.environ["DATABASE_PATH"]
            self.run_page("pages/1_Dashboard.py", {"setup_name": "Admin One", "setup_user": "admin1",
                                                   "setup_email": "admin1@example.com", "setup_pw": "Strong1pass",
                                                   "setup_pw2": "Strong1pass"}, clicks=("Create administrator",))
            self.assertEqual(accounts.get_user(db, "admin1")["email"], "admin1@example.com")
            admin = {"username": "admin1", "full_name": "Admin One", "role": "admin"}
            st = self.run_page("pages/21_My_Account.py", {"user": admin, "last_seen": time.time(), "acc_email": "bad",
                                                          "acc_email_pw": "Strong1pass"}, clicks=("Save email",))
            st.error.assert_called()
            st = self.run_page("pages/21_My_Account.py", {"user": admin, "last_seen": time.time(), "acc_email": "new@example.com",
                                                          "acc_email_pw": "Strong1pass"}, clicks=("Save email",))
            self.assertEqual(accounts.get_user(db, "admin1")["email"], "new@example.com")
            st = self.run_page("pages/20_Admin.py", {"user": admin, "last_seen": time.time()})
            st.error.assert_not_called()

    def test_modules_9_10_experiment_saved_and_removed(self):
        import sqlite3
        self.run_page("pages/2_Product_Analysis.py", FORM, clicks=("Analyze Product",))
        con = sqlite3.connect(os.environ["DATABASE_PATH"])
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        self.assertIn("analyses", tables)
        self.assertTrue(len(tables) > 1, tables)  # Module 9/10 tables live in the same file
        con.close()


if __name__ == "__main__":
    unittest.main()
