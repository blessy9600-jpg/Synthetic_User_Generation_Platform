"""
Module 3 - Memory System
========================
Each synthetic user remembers earlier answers so later answers stay consistent.

    Q1: What is your shopping budget?   A: My budget is Rs.2,000.
    Q2: Would you purchase a Rs.5,000 product?  -> memory says no, budget was 2,000.

Extras beyond the basic notebook version:
  * timestamps and a topic tag for each memory
  * recall(topic) and has_memory(topic)
  * remember_budget() / get_budget() helpers
  * check_purchase_consistency(price) -> yes / stretch / no, based on the stated budget
  * save/load to JSON
  * MemoryManager to hold the memory of many users

Run it on its own:   python modules/module3_memory.py
"""
import json
import re
from datetime import datetime


def extract_amount(text):
    """Pull a rupee amount from text, e.g. 'Rs. 2,000' -> 2000. None if no number."""
    match = re.search(r"(\d[\d,]*)", str(text))
    return int(match.group(1).replace(",", "")) if match else None


class UserMemory:
    def __init__(self, user_id=None):
        self.user_id = user_id
        self.memory = []

    # ---- basic API (same as the notebook) ----
    def add_memory(self, question, answer, topic=None):
        self.memory.append({
            "question": question,
            "answer": answer,
            "topic": topic or question.lower(),
            "time": datetime.now().isoformat(timespec="seconds"),
        })

    def show_memory(self):
        return self.memory

    # ---- extras ----
    def recall(self, topic):
        """Latest answer whose topic or question contains the given text, else None."""
        topic = topic.lower()
        for item in reversed(self.memory):
            if topic in item["topic"].lower() or topic in item["question"].lower():
                return item["answer"]
        return None

    def has_memory(self, topic):
        return self.recall(topic) is not None

    def remember_budget(self, amount):
        self.add_memory("Shopping budget", str(int(amount)), topic="budget")

    def get_budget(self):
        return extract_amount(self.recall("budget") or "")

    def check_purchase_consistency(self, price):
        """
        Compare a price with the budget the user stated earlier.
        Returns (decision, message) where decision is 'yes', 'stretch', 'no' or 'unknown'.
        """
        budget = self.get_budget()
        if budget is None:
            return "unknown", "No budget has been stated yet."
        if price <= budget:
            return "yes", f"Fits the Rs.{budget:,} budget stated earlier."
        if price <= budget * 1.25:
            return "stretch", f"Slightly above the Rs.{budget:,} budget stated earlier."
        return "no", f"Rs.{price:,} is well above the Rs.{budget:,} budget stated earlier."

    def clear(self):
        self.memory = []

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"user_id": self.user_id, "memory": self.memory}, f, indent=2)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        obj = cls(data.get("user_id"))
        obj.memory = data.get("memory", [])
        return obj


class MemoryManager:
    """Holds one UserMemory per user id."""

    def __init__(self):
        self._store = {}

    def get(self, user_id):
        if user_id not in self._store:
            self._store[user_id] = UserMemory(user_id)
        return self._store[user_id]

    def all(self):
        return self._store


if __name__ == "__main__":
    print("--- Module 3: Memory System ---")
    user_memory = UserMemory("U001")
    user_memory.add_memory("Shopping budget", "2000", topic="budget")
    user_memory.add_memory("Preferred category", "Electronics", topic="category")
    print("Stored memory:")
    for item in user_memory.show_memory():
        print(" ", item)

    print("\nConsistency check for a Rs.5,000 product:")
    print(" ", user_memory.check_purchase_consistency(5000))
    print("Consistency check for a Rs.2,400 product:")
    print(" ", user_memory.check_purchase_consistency(2400))
    print("Consistency check for a Rs.1,500 product:")
    print(" ", user_memory.check_purchase_consistency(1500))
