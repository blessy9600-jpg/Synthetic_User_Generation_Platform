import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import Config  # noqa: E402
from services import demo_engine, scoring  # noqa: E402
from services.ai_service import AIService  # noqa: E402
from utils.validation import EXAMPLE, clean_form  # noqa: E402
from utils import exporters  # noqa: E402


class Cfg(Config):
    GEMINI_API_KEY = ""
    DATABASE = ":memory:"


class Engine(unittest.TestCase):
    def test_deterministic_and_ranges(self):
        d = dict(EXAMPLE, price=4999.0)
        r1, _ = demo_engine.analyse(d)
        r2, _ = demo_engine.analyse(d)
        self.assertEqual(r1, r2)
        s = r1["sentiment"]
        self.assertEqual(s["positive"] + s["neutral"] + s["negative"], 100)
        self.assertTrue(0 <= r1["purchase_interest"]["score"] <= 100)
        self.assertEqual(len(r1["personas"]), 5)
        self.assertIn(r1["recommendation"]["verdict"], ("Promising Product", "Needs Improvement", "High Risk"))

    def test_cheaper_is_not_worse(self):
        hi, _ = demo_engine.analyse(dict(EXAMPLE, price=60000.0))
        lo, _ = demo_engine.analyse(dict(EXAMPLE, price=1999.0))
        self.assertGreater(lo["purchase_interest"]["score"], hi["purchase_interest"]["score"])

    def test_scoring_rules(self):
        self.assertEqual(scoring.level_for(70), "High")
        self.assertEqual(scoring.level_for(50), "Medium")
        self.assertEqual(scoring.level_for(10), "Low")
        self.assertEqual(scoring.verdict_for(80, 10), "Promising Product")
        self.assertEqual(scoring.verdict_for(30, 10), "High Risk")
        self.assertEqual(scoring.verdict_for(50, 20), "Needs Improvement")


class Validation(unittest.TestCase):
    def test_good_form(self):
        data, errors = clean_form(EXAMPLE)
        self.assertEqual(errors, {})
        self.assertEqual(data["price"], 4999.0)

    def test_bad_forms(self):
        for over in ({"name": ""}, {"price": "abc"}, {"price": "-5"}, {"price": "nan"}, {"category": "Nope"},
                     {"description": "x" * 2001}):
            _, errors = clean_form(dict(EXAMPLE, **over))
            self.assertTrue(errors, over)

    def test_csv_formula_injection_neutralised(self):
        a = {"product_name": "=HYPERLINK(\"http://x\")", "category": "Other", "price": 1, "created_at": "now",
             "result": {"purchase_interest": {"score": 1, "level": "Low"},
                        "sentiment": {"positive": 1, "neutral": 1, "negative": 98},
                        "recommendation": {"verdict": "High Risk"}}}
        self.assertIn("'=HYPERLINK", exporters.csv_bytes(a).decode("utf-8"))


class FakeModels:
    def __init__(self, fn): self.fn = fn
    def generate_content(self, model, contents, config): return self.fn(model, config)


class FakeClient:
    def __init__(self, fn): self.models = FakeModels(fn)


class Resp:
    def __init__(self, text): self.text = text


class Gemini(unittest.TestCase):
    def cfg(self):
        class C(Cfg):
            GEMINI_API_KEY = "k"
        return C

    def test_garbage_falls_back_to_demo(self):
        ai = AIService(self.cfg(), client_factory=lambda: FakeClient(lambda m, c: Resp("not json")))
        result, meta = ai.analyse(dict(EXAMPLE, price=4999.0))
        self.assertEqual(meta["mode"], "demo")
        self.assertTrue(meta["warning"])
        self.assertEqual(len(result["personas"]), 5)

    def test_good_response_used(self):
        import json
        good = {"sentiment": {"positive": 55.5, "neutral": 25, "negative": 20}, "purchase_interest_score": 71,
                "purchase_interest_level": "high", "purchase_interest_explanation": "Good fit.",
                "personas": [{"name": f"Asha {i}", "profile": "p", "reaction": "r", "positives": ["a"],
                              "concerns": [], "purchase_interest": "high"} for i in range(5)],
                "strengths": ["s"], "problems": ["p"], "improvements": ["i"],
                "market_opportunity": {"level": "Medium", "assessment": "x"},
                "recommendation": {"verdict": "High Risk", "explanation": "e"}}
        ai = AIService(self.cfg(), client_factory=lambda: FakeClient(lambda m, c: Resp(json.dumps(good))))
        result, meta = ai.analyse(dict(EXAMPLE, price=4999.0))
        self.assertEqual(meta["mode"], "gemini")
        self.assertEqual(sum(result["sentiment"].values()), 100)
        self.assertEqual(result["purchase_interest"]["level"], "High")
        self.assertEqual(result["recommendation"]["verdict"], "Promising Product")  # contradiction repaired
        self.assertIn("simulation", result)

    def test_error_not_leaked(self):
        def boom(m, c): raise RuntimeError("secret-key-abc leaked?")
        ai = AIService(self.cfg(), client_factory=lambda: FakeClient(boom))
        _, meta = ai.analyse(dict(EXAMPLE, price=4999.0))
        self.assertNotIn("secret-key-abc", meta["warning"])

    def test_ask_returns_text_and_falls_over_models(self):
        seen = []

        def fn(model, config):
            seen.append(model)
            if len(seen) == 1:
                raise RuntimeError("first model down")
            return Resp("  Try a student discount.  ")
        ai = AIService(self.cfg(), client_factory=lambda: FakeClient(fn))
        self.assertEqual(ai.ask("how to attract students?"), "Try a student discount.")
        self.assertEqual(len(seen), 2)

    def test_ask_without_key_raises(self):
        with self.assertRaises(RuntimeError):
            AIService(Cfg, client_factory=lambda: FakeClient(lambda m, c: Resp("x"))).ask("hi")

    def test_no_key_never_calls(self):
        calls = []
        ai = AIService(Cfg, client_factory=lambda: calls.append(1))
        _, meta = ai.analyse(dict(EXAMPLE, price=4999.0))
        self.assertEqual((meta["mode"], calls), ("demo", []))


class Insights(unittest.TestCase):
    def setUp(self):
        from database import Database
        data, _ = clean_form(EXAMPLE)
        res, meta = demo_engine.analyse(data)
        db = Database(":memory:")
        self.a = db.get(db.save(data, res, meta))

    def test_readiness_and_swot(self):
        from utils import insights
        rd = insights.readiness(self.a)
        self.assertTrue(0 <= rd["score"] <= 100)
        self.assertEqual(round(sum(c["points"] for c in rd["checks"])), rd["score"])
        if self.a["result"]["recommendation"]["verdict"] == "High Risk":
            self.assertEqual(rd["verdict"], "Not ready yet")
        self.assertEqual(set(insights.swot(self.a)), {"Strengths", "Weaknesses", "Opportunities", "Threats"})
        self.assertTrue(insights.action_plan(self.a))

    def test_price_optimiser_and_what_if(self):
        from utils import insights
        opt = insights.optimise_price(self.a)
        self.assertGreater(len(opt["rows"]), 5)
        self.assertIn(opt["best_revenue"], opt["rows"])
        w = insights.what_if(self.a, {"price": 1999.0})
        self.assertEqual(w["delta"]["score"], w["new"]["score"] - w["base"]["score"])
        same = insights.what_if(self.a, {})
        self.assertEqual(same["delta"]["score"], 0)

    def test_ask_personas(self):
        from utils import insights
        rows = insights.ask_personas(self.a, "What would you improve?")
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(r["answer"] for r in rows))


if __name__ == "__main__":
    unittest.main()
