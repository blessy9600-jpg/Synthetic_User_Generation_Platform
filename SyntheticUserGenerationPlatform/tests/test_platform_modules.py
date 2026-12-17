"""Quick checks for all six modules:  python -m unittest discover tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules import (module1_persona as m1, module2_behavior as m2, module3_memory as m3,
                     module4_psychology as m4, module5_interview as m5,
                     module6_product_testing as m6, module7_journey as m7,
                     module8_agents as m8)


class Tests(unittest.TestCase):
    def test_m1_seed_is_reproducible(self):
        self.assertEqual(m1.generate_population(5, seed=1), m1.generate_population(5, seed=1))

    def test_m1_fields(self):
        p = m1.generate_population(1, seed=1)[0]
        for k in ("name", "age", "occupation", "interest", "budget", "budget_amount", "city"):
            self.assertIn(k, p)

    def test_m2_rules(self):
        base = m1.generate_population(1, seed=1)[0]
        for occ, want in [("Student", "Price conscious"), ("Software Engineer", "Technology focused"),
                          ("Business Owner", "Value focused"), ("Teacher", "Convenience focused"),
                          ("Doctor", "Quality focused")]:
            self.assertEqual(m2.generate_behavior(dict(base, occupation=occ))["behavior"], want)

    def test_m3_consistency(self):
        mem = m3.UserMemory()
        mem.add_memory("Shopping budget", "2000", topic="budget")
        self.assertEqual(mem.check_purchase_consistency(5000)[0], "no")
        self.assertEqual(mem.check_purchase_consistency(1500)[0], "yes")
        self.assertEqual(m3.extract_amount("Rs. 2,000"), 2000)

    def test_m4_traits(self):
        psy = m4.generate_psychology()
        self.assertEqual(set(psy), set(m4.TRAITS))

    def test_m5_memory_consistency(self):
        p = m4.attach_psychology(m2.generate_behavior(m1.generate_population(1, seed=2)[0]))
        mem = m3.UserMemory()
        mem.remember_budget(2000)
        self.assertTrue(m5.generate_answer("Would you purchase a Rs.5,000 product?", p, mem).startswith("No"))

    def test_m6_simulation(self):
        df = m6.run_simulation(m6.make_product(), n=30, seed=1)
        self.assertEqual(len(df), 30)
        self.assertTrue(0 <= m6.purchase_intent(df) <= 100)
        self.assertTrue(df["rating"].between(1, 5).all())

    def test_m6_cheaper_sells_better(self):
        sweep = m6.price_sweep(m6.make_product(), [1500, 20000], n=60, seed=3)
        self.assertGreater(sweep.iloc[0]["purchase_intent"], sweep.iloc[1]["purchase_intent"])

    def test_m7_notebook_journey(self):
        base = m1.generate_population(1, seed=1)[0]
        low = m7.simulate_journey(dict(base, budget="Low"), extended=False)
        self.assertEqual(low[2], "Check Discounts")
        self.assertEqual(len(low), 7)
        high = m7.simulate_journey(dict(base, budget="High"), extended=False)
        self.assertEqual(high, m7.BASE_JOURNEY)

    def test_m7_outcome_and_funnel(self):
        import random
        rng = random.Random(1)
        people = [m4.attach_psychology(m2.generate_behavior(p), rng)
                  for p in m1.generate_population(20, seed=1)]
        outs = [m7.simulate_journey_with_outcome(p, m6.make_product(), rng) for p in people]
        f = m7.journey_funnel(outs)
        self.assertEqual(f.iloc[0]["reached"], 20)
        self.assertTrue((f["drop_off_pct"].between(0, 100)).all())

    def test_m8_orchestrator_like_notebook(self):
        r = m8.main_orchestrator(seed=1)
        for k in ("persona", "interview", "testing", "journey"):
            self.assertIn(k, r)
        self.assertIsInstance(r["interview"], str)

    def test_m8_population(self):
        prod = m6.make_product()
        pop = m8.population_orchestrator(prod, 20, seed=1)
        self.assertEqual(len(pop["reactions"]), 20)
        self.assertIn("Purchase intent", m8.build_report(prod, pop))


if __name__ == "__main__":
    unittest.main()


class RealisticPersonas(unittest.TestCase):
    def test_age_fits_occupation(self):
        floor = {"Student": (18, 26), "Software Engineer": (22, 55), "Business Owner": (25, 62), "Teacher": (23, 60),
                 "Homemaker": (25, 60), "Doctor": (27, 65), "Freelancer": (21, 50)}
        for p in m1.generate_population(1500, seed=11):
            lo, hi = floor[p["occupation"]]
            self.assertTrue(lo <= p["age"] <= hi, (p["occupation"], p["age"]))

    def test_no_doctor_under_27_and_doctors_are_not_low_budget(self):
        docs = [p for p in m1.generate_population(3000, seed=3) if p["occupation"] == "Doctor"]
        self.assertTrue(docs)
        self.assertTrue(all(d["age"] >= 27 and d["budget"] != "Low" for d in docs))

    def test_names_have_a_surname_and_interest_fits_the_job(self):
        ps = m1.generate_population(2000, seed=4)
        self.assertTrue(all(len(p["name"].split()) == 2 for p in ps))
        docs = [p for p in ps if p["occupation"] == "Doctor"]
        self.assertGreater(sum(p["interest"] == "Healthcare" for p in docs) / len(docs), 0.35)

    def test_toolkit_personas_have_believable_ages(self):
        from modules import module10_experiments as m10
        for p in m10.generate_multiple_personas(800, seed=2):
            if p["occupation"] == "Student":
                self.assertLessEqual(p["age"], 26)
            else:
                self.assertGreaterEqual(p["age"], 22)

    def test_older_saved_names_still_display_cleanly(self):
        from services import demo_engine as de
        self.assertEqual(de.display_name("Priya_123"), "Priya")
        self.assertEqual(de.display_name("Priya Nair"), "Priya Nair")
        self.assertEqual(de._first("Priya Nair"), "Priya")
