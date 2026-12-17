"""
Module 1 - Persona Generator
============================
Creates synthetic users (virtual customers) with a demographic profile:
name, age, gender, occupation, interest, budget level, budget amount (INR) and city.

Extras beyond the basic notebook version:
  * reproducible output through a seed
  * budget is correlated with occupation AND age (a fresher earns less than a senior professional)
  * age fits the occupation (a practising doctor is at least 27, students are 18 to 26 ...)
  * occupations appear in realistic proportions (few doctors, many students and homemakers)
  * interests follow the occupation (doctors lean to healthcare, teachers to education ...)
  * realistic Indian first name plus surname
  * numeric budget amount in rupees, not just Low / Medium / High
  * city and city tier
  * generate_population(n) for many users, plus JSON export

Run it on its own:   python modules/module1_persona.py
"""
import json
import random

OCCUPATIONS = [
    "Student",
    "Software Engineer",
    "Business Owner",
    "Teacher",
    "Homemaker",
    "Doctor",
    "Freelancer",
]

INTERESTS = ["Technology", "Shopping", "Education", "Finance", "Healthcare"]

# How common each occupation is in the simulated market (relative weights, same order as OCCUPATIONS).
OCCUPATION_WEIGHTS = [24, 17, 11, 12, 15, 5, 16]

BUDGET_LEVELS = ["Low", "Medium", "High"]

# Rupee range (min, max) of a typical shopping budget for each level.
BUDGET_RANGES = {
    "Low": (500, 2000),
    "Medium": (2000, 8000),
    "High": (8000, 30000),
}

# Probability of [Low, Medium, High] budget for each occupation.
BUDGET_WEIGHTS = {
    "Student": [0.70, 0.25, 0.05],
    "Software Engineer": [0.05, 0.40, 0.55],
    "Business Owner": [0.05, 0.30, 0.65],
    "Teacher": [0.25, 0.60, 0.15],
    "Homemaker": [0.35, 0.50, 0.15],
    "Doctor": [0.00, 0.30, 0.70],
    "Freelancer": [0.25, 0.50, 0.25],
}

CITIES = {
    "Chennai": 1, "Bengaluru": 1, "Mumbai": 1, "Delhi": 1, "Hyderabad": 1,
    "Pune": 1, "Kolkata": 1, "Ahmedabad": 2, "Coimbatore": 2, "Jaipur": 2,
    "Madurai": 3, "Mysuru": 3,
}

# Interests that fit each occupation (same five interests, weighted instead of random).
INTEREST_WEIGHTS = {
    "Student": {"Technology": 30, "Education": 35, "Shopping": 20, "Finance": 5, "Healthcare": 10},
    "Software Engineer": {"Technology": 50, "Finance": 20, "Shopping": 15, "Education": 10, "Healthcare": 5},
    "Business Owner": {"Finance": 40, "Shopping": 25, "Technology": 20, "Education": 5, "Healthcare": 10},
    "Teacher": {"Education": 50, "Shopping": 15, "Technology": 15, "Healthcare": 10, "Finance": 10},
    "Homemaker": {"Shopping": 40, "Healthcare": 25, "Education": 15, "Finance": 15, "Technology": 5},
    "Doctor": {"Healthcare": 50, "Finance": 20, "Technology": 15, "Education": 10, "Shopping": 5},
    "Freelancer": {"Technology": 35, "Finance": 25, "Shopping": 20, "Education": 15, "Healthcare": 5},
}

FEMALE_NAMES = ["Ananya", "Diya", "Isha", "Meera", "Priya", "Sneha", "Kavya",
                "Nisha", "Pooja", "Lakshmi", "Harini", "Divya", "Swathi", "Aishwarya", "Keerthana"]
MALE_NAMES = ["Aarav", "Vihaan", "Arjun", "Rohan", "Karthik", "Aditya", "Rahul",
              "Siddharth", "Vikram", "Manoj", "Imran", "Suresh", "Naveen", "Prakash", "Ganesh"]
SURNAMES = ["Sharma", "Iyer", "Nair", "Reddy", "Kumar", "Patel", "Singh", "Menon", "Rao", "Das",
            "Khan", "Joshi", "Pillai", "Gupta", "Krishnan", "Mehta", "Banerjee", "Naidu"]

GENDERS = ["Female", "Male", "Non-binary"]


# (youngest, most common, oldest) age for each occupation.
AGE_RANGES = {
    "Student": (18, 21, 26),             # college and postgraduate students
    "Software Engineer": (22, 29, 55),
    "Business Owner": (25, 41, 62),
    "Teacher": (23, 36, 60),             # after graduation and B.Ed
    "Homemaker": (25, 40, 60),
    "Doctor": (27, 38, 65),              # after MBBS, internship and registration
    "Freelancer": (21, 30, 50),
}


def _age_for(occupation, rng):
    """A believable age for the occupation: most people sit near the common age, few at the extremes."""
    low, mode, high = AGE_RANGES.get(occupation, (22, 35, 60))
    return int(round(rng.triangular(low, high, mode)))


def _budget_for(occupation, age, rng):
    """Budget level from occupation and age: early-career people have less, senior people more."""
    w = list(BUDGET_WEIGHTS[occupation])
    if occupation not in ("Student", "Homemaker"):
        if age < 26:
            w = [w[0] * 2.0, w[1] * 1.2, w[2] * 0.4]
        elif age >= 40:
            w = [w[0] * 0.5, w[1] * 0.9, w[2] * 1.3]
    return rng.choices(BUDGET_LEVELS, weights=w)[0]


def generate_persona(rng=None, user_id=None):
    """Return one synthetic user as a dictionary."""
    rng = rng or random.Random()
    occupation = rng.choices(OCCUPATIONS, weights=OCCUPATION_WEIGHTS)[0]
    age = _age_for(occupation, rng)
    budget = _budget_for(occupation, age, rng)
    low, high = BUDGET_RANGES[budget]
    city = rng.choice(list(CITIES))

    gender = rng.choices(GENDERS, weights=[0.48, 0.48, 0.04])[0]
    names = FEMALE_NAMES if gender == "Female" else MALE_NAMES if gender == "Male" \
        else FEMALE_NAMES + MALE_NAMES
    interests = INTEREST_WEIGHTS[occupation]

    persona = {
        "user_id": user_id or f"U{rng.randint(1000, 9999)}",
        "name": f"{rng.choice(names)} {rng.choice(SURNAMES)}",
        "age": age,
        "gender": gender,
        "occupation": occupation,
        "interest": rng.choices(list(interests), weights=list(interests.values()))[0],
        "budget": budget,
        "budget_amount": int(round(rng.randint(low, high), -2)),
        "city": city,
        "city_tier": CITIES[city],
    }
    return persona


def generate_population(n=30, seed=None):
    """Return a list of n personas. Use a seed to get the same market again."""
    rng = random.Random(seed)
    return [generate_persona(rng, user_id=f"U{i:03d}") for i in range(1, n + 1)]


def save_population(personas, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(personas, f, indent=2, ensure_ascii=False)


def load_population(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    print("--- Module 1: Persona Generator ---")
    print("Single persona:")
    print(json.dumps(generate_persona(random.Random(1)), indent=2))
    print("\nPopulation of 5 (seed=42):")
    for p in generate_population(5, seed=42):
        print(f"  {p['user_id']} {p['name']:<15} {p['age']:>2} {p['occupation']:<18} "
              f"{p['budget']:<6} Rs.{p['budget_amount']:<6} {p['city']}")
