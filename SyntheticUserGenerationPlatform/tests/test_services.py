import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services import accounts, benchmark, business, demo_engine, extras, intel, mailer, pdf_report, workflow  # noqa: E402
from utils import batch  # noqa: E402


class Accounts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "a.db")
        self.addCleanup(self.tmp.cleanup)

    def test_create_and_login(self):
        self.assertFalse(accounts.has_users(self.db))
        accounts.create_user(self.db, "admin1", "Strong1pass", "admin", "Ada")
        self.assertTrue(accounts.has_users(self.db))
        user = accounts.authenticate(self.db, "ADMIN1", "Strong1pass")  # usernames are case-insensitive
        self.assertEqual(user["role"], "admin")
        with self.assertRaises(accounts.AccountError):
            accounts.authenticate(self.db, "admin1", "nope")
        with self.assertRaises(accounts.AccountError):
            accounts.authenticate(self.db, "ghost", "Strong1pass")

    def test_password_is_hashed_and_rules_apply(self):
        import sqlite3
        accounts.create_user(self.db, "ann", "Strong1pass", "viewer")
        raw = sqlite3.connect(self.db).execute("select hash, salt from accounts").fetchone()
        self.assertNotIn(b"Strong1pass", raw[0])
        self.assertEqual(len(raw[1]), 16)
        for bad in ("short1A", "alllowercase1", "NoDigitsHere"):
            with self.assertRaises(accounts.AccountError):
                accounts.create_user(self.db, "bob", bad, "viewer")
        with self.assertRaises(accounts.AccountError):
            accounts.create_user(self.db, "ann", "Strong1pass", "viewer")  # duplicate
        with self.assertRaises(accounts.AccountError):
            accounts.create_user(self.db, "x", "Strong1pass", "viewer")  # username too short
        with self.assertRaises(accounts.AccountError):
            accounts.create_user(self.db, "carl", "Strong1pass", "boss")  # unknown role

    def test_lockout_after_five_failures(self):
        accounts.create_user(self.db, "ann", "Strong1pass", "analyst")
        for _ in range(5):
            with self.assertRaises(accounts.AccountError):
                accounts.authenticate(self.db, "ann", "bad")
        with self.assertRaises(accounts.AccountError) as ctx:
            accounts.authenticate(self.db, "ann", "Strong1pass")
        self.assertIn("Too many", str(ctx.exception))

    def test_last_admin_protected_and_disable(self):
        accounts.create_user(self.db, "root", "Strong1pass", "admin")
        accounts.create_user(self.db, "ann", "Strong1pass", "analyst")
        with self.assertRaises(accounts.AccountError):
            accounts.set_role(self.db, "root", "viewer", "root")
        with self.assertRaises(accounts.AccountError):
            accounts.set_active(self.db, "root", False, "root")
        accounts.set_active(self.db, "ann", False, "root")
        with self.assertRaises(accounts.AccountError):
            accounts.authenticate(self.db, "ann", "Strong1pass")

    def test_password_change_audit_and_permissions(self):
        accounts.create_user(self.db, "ann", "Strong1pass", "analyst")
        accounts.change_password(self.db, "ann", "Strong1pass", "Newpass2ok")
        accounts.authenticate(self.db, "ann", "Newpass2ok")
        actions = {e["action"] for e in accounts.audit(self.db)}
        self.assertTrue({"user_created", "password_changed", "login"} <= actions)
        self.assertTrue(accounts.can("analyst", "delete"))
        self.assertFalse(accounts.can("viewer", "create"))
        self.assertFalse(accounts.can("analyst", "admin"))
        self.assertTrue(accounts.can("admin", "admin"))
        self.assertFalse(accounts.can("none", "view"))

    def test_sql_injection_in_username_is_harmless(self):
        accounts.create_user(self.db, "ann", "Strong1pass", "analyst")
        with self.assertRaises(accounts.AccountError):
            accounts.authenticate(self.db, "' OR 1=1 --", "x")
        self.assertTrue(accounts.has_users(self.db))


class Email(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "m.db")
        self.addCleanup(self.tmp.cleanup)
        accounts.create_user(self.db, "ann", "Strong1pass", "analyst", "Ann", email="Ann@Example.com")
        accounts.create_user(self.db, "bob", "Strong1pass", "viewer")

    def test_email_is_validated_lowercased_and_unique(self):
        self.assertEqual(accounts.get_user(self.db, "ann")["email"], "ann@example.com")
        for bad in ("nope", "a@b", "x y@z.com", "a@" + "b" * 130 + ".com"):
            with self.assertRaises(accounts.AccountError):
                accounts.create_user(self.db, "carl", "Strong1pass", "viewer", email=bad)
        with self.assertRaises(accounts.AccountError):
            accounts.create_user(self.db, "carl", "Strong1pass", "viewer", email="ANN@example.com")
        accounts.set_email(self.db, "bob", "bob@example.com", "ann")
        with self.assertRaises(accounts.AccountError):
            accounts.set_email(self.db, "bob", "ann@example.com", "ann")
        accounts.set_email(self.db, "bob", "", "ann")  # removing an email is allowed
        self.assertEqual(accounts.get_user(self.db, "bob")["email"], "")

    def test_change_email_needs_the_password(self):
        with self.assertRaises(accounts.AccountError):
            accounts.change_email(self.db, "ann", "wrong", "new@example.com")
        accounts.change_email(self.db, "ann", "Strong1pass", "new@example.com")
        self.assertEqual(accounts.get_user(self.db, "ann")["email"], "new@example.com")

    def test_old_database_gets_the_email_column(self):
        import sqlite3
        old = str(Path(self.tmp.name) / "old.db")
        con = sqlite3.connect(old)
        con.execute("CREATE TABLE accounts (username TEXT PRIMARY KEY, full_name TEXT NOT NULL DEFAULT '', role TEXT NOT NULL, "
                    "salt BLOB NOT NULL, hash BLOB NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, last_login TEXT)")
        con.commit()
        con.close()
        accounts.create_user(old, "zed", "Strong1pass", "admin", email="z@example.com")
        self.assertEqual(accounts.get_user(old, "zed")["email"], "z@example.com")

    def test_reset_by_username_or_email(self):
        for ident in ("ann", "ANN@example.com"):
            info = accounts.request_reset(self.db, ident)
            self.assertEqual(info["username"], "ann")
            self.assertEqual(len(info["code"]), 8)
            accounts.complete_reset(self.db, ident, info["code"].lower(), "Brandnew9pw")  # code is not case sensitive
            accounts.authenticate(self.db, "ann", "Brandnew9pw")
            with self.assertRaises(accounts.AccountError):  # one use only
                accounts.complete_reset(self.db, ident, info["code"], "Another9pass")
            import sqlite3
            sqlite3.connect(self.db).execute("DELETE FROM password_resets").connection.commit()  # skip the cooldown

    def test_code_is_stored_hashed(self):
        import sqlite3
        info = accounts.request_reset(self.db, "ann")
        raw = sqlite3.connect(self.db).execute("SELECT code_hash, salt FROM password_resets").fetchone()
        self.assertNotIn(info["code"].encode(), raw[0])
        self.assertEqual(len(raw[1]), 16)

    def test_unknown_disabled_and_cooldown_look_the_same(self):
        self.assertIsNone(accounts.request_reset(self.db, "nobody"))
        self.assertIsNone(accounts.request_reset(self.db, ""))
        self.assertIsNotNone(accounts.request_reset(self.db, "ann"))
        self.assertIsNone(accounts.request_reset(self.db, "ann"))  # asked again within a minute
        accounts.create_user(self.db, "root", "Strong1pass", "admin")
        accounts.set_active(self.db, "bob", False, "root")
        self.assertIsNone(accounts.request_reset(self.db, "bob"))
        with self.assertRaises(accounts.AccountError) as ctx:
            accounts.complete_reset(self.db, "nobody", "ABCDEFGH", "Brandnew9pw")
        self.assertIn("not valid", str(ctx.exception))

    def test_five_wrong_guesses_burn_the_code(self):
        info = accounts.request_reset(self.db, "ann")
        for _ in range(5):
            with self.assertRaises(accounts.AccountError):
                accounts.complete_reset(self.db, "ann", "WRONGCODE", "Brandnew9pw")
        with self.assertRaises(accounts.AccountError):  # even the right code no longer works
            accounts.complete_reset(self.db, "ann", info["code"], "Brandnew9pw")
        with self.assertRaises(accounts.AccountError):
            accounts.authenticate(self.db, "ann", "Brandnew9pw")

    def test_expired_code_and_weak_password(self):
        import sqlite3
        info = accounts.request_reset(self.db, "ann")
        with self.assertRaises(accounts.AccountError) as ctx:  # weak password: reported, and the code survives
            accounts.complete_reset(self.db, "ann", info["code"], "weak")
        self.assertIn("8 characters", str(ctx.exception))
        con = sqlite3.connect(self.db)
        con.execute("UPDATE password_resets SET expires_at = '2000-01-01T00:00:00+00:00'")
        con.commit()
        con.close()
        with self.assertRaises(accounts.AccountError):
            accounts.complete_reset(self.db, "ann", info["code"], "Brandnew9pw")

    def test_reset_clears_a_lockout(self):
        for _ in range(5):
            with self.assertRaises(accounts.AccountError):
                accounts.authenticate(self.db, "ann", "bad")
        with self.assertRaises(accounts.AccountError) as ctx:
            accounts.authenticate(self.db, "ann", "Strong1pass")
        self.assertIn("Too many", str(ctx.exception))
        info = accounts.request_reset(self.db, "ann")
        accounts.complete_reset(self.db, "ann", info["code"], "Brandnew9pw")
        import time
        time.sleep(1.1)  # timestamps have one-second resolution
        accounts.authenticate(self.db, "ann", "Brandnew9pw")
        actions = {e["action"] for e in accounts.audit(self.db)}
        self.assertTrue({"reset_requested", "password_reset_by_code"} <= actions)

    def test_mailer_console_and_smtp(self):
        import io
        from contextlib import redirect_stderr
        from unittest.mock import MagicMock, patch

        class NoSmtp:
            SMTP_HOST = ""
        buf = io.StringIO()
        with redirect_stderr(buf):
            self.assertEqual(mailer.send("a@b.co", "Subject here", "Body CODE123", NoSmtp), "console")
        self.assertIn("CODE123", buf.getvalue())

        class Smtp:
            SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_TLS = "mail.test", 587, "u", "SECRETPW", "", True
        server = MagicMock()
        with patch("services.mailer.smtplib.SMTP", return_value=server) as smtp:
            server.__enter__.return_value = server
            self.assertEqual(mailer.send("a@b.co", "S", "B", Smtp), "smtp")
        smtp.assert_called_once_with("mail.test", 587, timeout=15)
        server.starttls.assert_called_once()
        server.login.assert_called_once_with("u", "SECRETPW")
        self.assertEqual(server.send_message.call_args[0][0]["To"], "a@b.co")
        with patch("services.mailer.smtplib.SMTP", side_effect=OSError("boom SECRETPW")):
            with self.assertRaises(mailer.MailError) as ctx:
                mailer.send("a@b.co", "S", "B", Smtp)
        self.assertNotIn("SECRETPW", str(ctx.exception))
        with self.assertRaises(mailer.MailError):
            mailer.send("", "S", "B", Smtp)
        subject, body = mailer.reset_message("Ann", "ABCD2345", 15)
        self.assertIn("ABCD2345", body)


class Workflow(unittest.TestCase):
    def test_status_notes_and_remove(self):
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d) / "w.db")
            self.assertEqual(workflow.get(db, 1)["status"], "Draft")
            workflow.set_status(db, 1, "In review", "ann")
            workflow.set_status(db, 1, "Approved", "bob")
            wf = workflow.get(db, 1)
            self.assertEqual((wf["status"], wf["owner"], wf["updated_by"]), ("Approved", "ann", "bob"))
            workflow.add_note(db, 1, "bob", "  Looks   good ")
            self.assertEqual(workflow.get(db, 1)["notes"][0]["note"], "Looks good")
            with self.assertRaises(ValueError):
                workflow.add_note(db, 1, "bob", "   ")
            with self.assertRaises(ValueError):
                workflow.set_status(db, 1, "Nonsense", "bob")
            self.assertEqual(workflow.statuses(db), {1: "Approved"})
            workflow.remove(db, 1)
            self.assertEqual(workflow.statuses(db), {})


class Business(unittest.TestCase):
    base = dict(intent_pct=50, price=1000, market_size=100_000, reach_pct=10, conversion_pct=30, unit_cost=400,
                fixed_cost=200_000, months=12, ramp_months=3)

    def test_numbers_add_up(self):
        r = business.forecast(**self.base)
        s = r["summary"]
        self.assertEqual(len(r["rows"]), 12)
        self.assertAlmostEqual(s["units"], 10_000 * 0.5 * 0.3, delta=15)
        self.assertEqual(s["unit_margin"], 600)
        self.assertEqual(s["break_even_units"], round(200_000 / 600))
        self.assertEqual(r["rows"][-1]["cumulative_profit"], s["profit"])

    def test_scenarios_ordered_and_validation(self):
        sc = business.all_scenarios(**self.base)
        self.assertLess(sc["Low"]["summary"]["units"], sc["Base"]["summary"]["units"])
        self.assertLess(sc["Base"]["summary"]["units"], sc["High"]["summary"]["units"])
        with self.assertRaises(ValueError):
            business.forecast(**dict(self.base, price=0))
        with self.assertRaises(ValueError):
            business.forecast(**dict(self.base, reach_pct=150))

    def test_loss_making_unit_never_breaks_even(self):
        s = business.forecast(**dict(self.base, unit_cost=1500))["summary"]
        self.assertIsNone(s["break_even_month"])
        self.assertIsNone(s["break_even_units"])


class Benchmark(unittest.TestCase):
    rivals = [{"name": "A", "price": 4000, "rating": 4.0}, {"name": "B", "price": 6000, "rating": 4.4},
              {"name": "", "price": 1, "rating": 1}, {"name": "C", "price": "x", "rating": 5}]

    def test_positions(self):
        r = benchmark.position(3000, 4.6, self.rivals)
        self.assertEqual((r["price_tag"], r["quadrant"]), ("Budget", "Value leader"))
        self.assertEqual(len(r["rivals"]), 2)  # blank name and bad price are dropped
        self.assertEqual(benchmark.position(9000, 3.0, self.rivals)["quadrant"], "Overpriced")
        self.assertEqual(benchmark.position(5000, 3.0, self.rivals)["quadrant"], "At risk")

    def test_needs_a_competitor(self):
        with self.assertRaises(ValueError):
            benchmark.position(1000, 3, [{"name": "", "price": None}])


class Batch(unittest.TestCase):
    def test_template_parses(self):
        rows = batch.parse(batch.TEMPLATE.encode())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["errors"], {})

    def test_sample_file_and_errors(self):
        sample = (Path(__file__).resolve().parent.parent / "assets" / "sample_products.csv").read_bytes()
        rows = batch.parse(sample)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["data"] for r in rows))
        bad = batch.parse(batch.TEMPLATE.encode() + b'"X","Nope","d","a","abc"\n')
        self.assertIsNone(bad[1]["data"])
        self.assertIn("price", bad[1]["errors"])

    def test_rejects_bad_files(self):
        with self.assertRaises(batch.BatchError):
            batch.parse(b"name,price\nA,1\n")  # missing columns
        with self.assertRaises(batch.BatchError):
            batch.parse(b"")
        with self.assertRaises(batch.BatchError):
            batch.parse(b"\xff\xfe\x00bad")
        with self.assertRaises(batch.BatchError):
            batch.parse(b"x" * (batch.MAX_BYTES + 1))
        many = batch.TEMPLATE + batch.TEMPLATE.split("\n")[1] + "\n"
        with self.assertRaises(batch.BatchError):
            batch.parse((batch.TEMPLATE.split("\n")[0] + "\n" + (batch.TEMPLATE.split("\n")[1] + "\n") * 26).encode())


def _analysis(**over):
    d = {"name": "PulseFit Smartwatch", "category": "Electronics & Gadgets",
         "description": "Budget smartwatch with heart-rate tracking, sleep analysis and a 7-day battery for fitness beginners",
         "target_audience": "Students and young professionals aged 18-30", "price": 4999.0,
         "features": "Heart rate, GPS, 7-day battery", "usp": "Hospital-grade tracking at a student price",
         "competitors": "boAt, Noise"}
    d.update(over)
    res, meta = demo_engine.analyse(d)
    return {"id": 1, "product_name": d["name"], "category": d["category"], "description": d["description"],
            "target_audience": d["target_audience"], "price": d["price"], "features": d["features"], "usp": d["usp"],
            "competitors": d["competitors"], "result": res, "meta": meta, "created_at": "2026-12-07T10:00:00"}


class Intel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = _analysis()

    def test_readiness_bands_and_factors(self):
        m = intel.market_readiness(self.a)
        self.assertTrue(0 <= m["score"] <= 100)
        self.assertEqual(round(sum(f["points"] for f in m["factors"])), m["score"])
        self.assertEqual([f["weight"] for f in m["factors"]], [20, 25, 15, 15, 15, 10])
        self.assertIn(m["category"], [b[1] for b in intel.READINESS_BANDS])
        self.assertEqual(intel._band(80), "Strong Market Potential")
        self.assertEqual(intel._band(79), "Promising with Improvements")
        self.assertEqual(intel._band(40), "Needs Further Validation")
        self.assertEqual(intel._band(39), "High Market Risk")

    def test_readiness_category_never_beats_the_verdict(self):
        a = _analysis()
        a["result"] = dict(a["result"], recommendation=dict(a["result"]["recommendation"], verdict="High Risk"))
        m = intel.market_readiness(a)
        self.assertIn(m["category"], ("Needs Further Validation", "High Market Risk"))

    def test_readiness_is_repeatable(self):
        self.assertEqual(intel.market_readiness(self.a)["score"], intel.market_readiness(self.a)["score"])

    def test_personas(self):
        cards = intel.persona_cards(self.a, 6)
        self.assertEqual(len(cards), 6)
        self.assertEqual(len({c["name"] + c["occupation"] for c in cards}), 6)
        for c in cards:
            self.assertIn(c["purchase_interest"], ("High", "Medium", "Low"))
            self.assertTrue(c["age_group"] and c["shopping"] and c["expectation"] and c["feedback"])

    def test_competitor_intel_tags_sources(self):
        res = intel.competitor_intel(self.a, [{"name": "boAt", "price": 3999, "features": "Bluetooth calling, Heart rate",
                                               "advantages": "Brand trust"}, {"name": "", "price": 1}])
        self.assertEqual(len(res["rivals"]), 1)
        self.assertTrue(all(i["source"] in ("you", "ai") for k in ("advantages", "competitor_advantages", "opportunities",
                                                                    "recommendations") for i in res[k]))
        self.assertTrue(any("Bluetooth calling" in i["text"] and i["source"] == "you" for i in res["competitor_advantages"]))
        self.assertEqual(res["pricing"][0]["Difference"], 1000.0)
        self.assertEqual(res["avg_price"], 3999)
        self.assertTrue(any(r["Feature"] == "Heart rate" and r["boAt"] and r["PulseFit Smartwatch"] for r in res["matrix"]))
        with self.assertRaises(ValueError):
            intel.competitor_intel(self.a, [{"name": "  "}])

    def test_pricing_maths_and_validation(self):
        res = intel.pricing_insights(self.a, 4999, 2800, None, None, [3999, 5500])
        self.assertEqual(res["margin"], 2199)
        self.assertAlmostEqual(res["margin_pct"], 44.0, places=1)
        for s in res["scenarios"]:
            self.assertEqual(s["profit_index"], (s["price"] - 2800) * s["buyers"])
        self.assertEqual(len({s["price"] for s in res["scenarios"]}), len(res["scenarios"]))
        self.assertLessEqual(res["best_profit"]["price"], 4999 * 1.5 + 1)
        self.assertEqual(intel.pricing_insights(self.a, 4999, 6000)["suitability"], "Below cost")
        with self.assertRaises(ValueError):
            intel.pricing_insights(self.a, 0, 10)
        with self.assertRaises(ValueError):
            intel.pricing_insights(self.a, 100, -1)

    def test_launch_scenarios(self):
        out = intel.launch_scenarios(self.a, [{"name": "A", "strategy": "College campus activation"},
                                              {"name": "B", "price": 3999, "discount_pct": 10, "strategy": "Retail and offline stores"}])
        self.assertEqual([o["name"] for o in out], ["A", "B"])
        self.assertEqual(out[0]["strategy_fit"], "Strong fit")
        self.assertAlmostEqual(out[1]["price"], 3599.1, places=1)
        self.assertEqual(out[1]["interested_per_1000"], round(out[1]["intent"] * 10))
        self.assertTrue(all(0 <= o["score"] <= 100 for o in out))

    def test_assistant_topics(self):
        for q, topic in (("How can I attract college students?", "students"), ("How can I make it more affordable?", "price"),
                         ("What features should I add?", "features"), ("What problems might customers face?", "problems"),
                         ("How can I differentiate from competitors?", "differentiation"), ("Help", "improve")):
            self.assertEqual(intel.assistant_answer(self.a, q)["topic"], topic, q)
        self.assertIn("simulated", intel.assistant_answer(self.a, "anything")["text"])

    def test_extras_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d) / "e.db")
            self.assertIsNone(extras.get(db, 1, "pricing"))
            extras.save(db, 1, "pricing", {"x": 1})
            extras.save(db, 1, "pricing", {"x": 2})
            self.assertEqual(extras.get(db, 1, "pricing"), {"x": 2})
            with self.assertRaises(ValueError):
                extras.save(db, 1, "bogus", {})
            extras.remove(db, 1)
            self.assertIsNone(extras.get(db, 1, "pricing"))

    def test_pdf_grows_with_saved_sections(self):
        plain = pdf_report.build_pdf(self.a)
        full = pdf_report.build_pdf(self.a, {"competitors": intel.competitor_intel(self.a, [{"name": "boAt", "price": 3999}]),
                                             "pricing": intel.pricing_insights(self.a, 4999, 2800)})
        self.assertTrue(plain.startswith(b"%PDF") and full.startswith(b"%PDF"))
        self.assertGreater(len(full), len(plain))


if __name__ == "__main__":
    unittest.main()


class Themes(unittest.TestCase):
    def test_every_theme_defines_every_variable(self):
        from utils import themes
        self.assertGreaterEqual(len(themes.names()), 4)
        for name in themes.names():
            css = themes.root_css(name)
            for var in ("--navy", "--accent", "--accent2", "--bg", "--line", "--muted", "--argb", "--a2rgb"):
                self.assertIn(var + ":", css, name)

    def test_unknown_theme_falls_back_to_default(self):
        from utils import themes
        self.assertEqual(themes.get("nope"), themes.THEMES[themes.DEFAULT_THEME])

    def test_choice_is_saved_per_user(self):
        import os, tempfile
        path = os.path.join(tempfile.mkdtemp(), "t.db")
        self.assertEqual(accounts.get_theme(path, "asha"), "")
        accounts.set_theme(path, "asha", "Slate Teal")
        accounts.set_theme(path, "ravi", "Forest Green")
        accounts.set_theme(path, "asha", "Lavender Mist")
        self.assertEqual(accounts.get_theme(path, "asha"), "Lavender Mist")
        self.assertEqual(accounts.get_theme(path, "ravi"), "Forest Green")
