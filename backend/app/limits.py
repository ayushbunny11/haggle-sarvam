"""Keeps strangers from using up the Sarvam credits. Counts reset at midnight in India."""

import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from threading import Lock

INDIA = timezone(timedelta(hours=5, minutes=30))
ROUNDS_PER_VISITOR = int(os.environ.get("ROUNDS_PER_VISITOR", 8))
ROUNDS_PER_DAY = int(os.environ.get("ROUNDS_PER_DAY", 60))
# A normal round needs about 20: lines, replies said aloud, and hints.
REQUESTS_PER_ROUND = 40


class DailyLimit:
    """Counts rounds in memory, so a restart starts the day again."""

    def __init__(self, per_visitor, per_day):
        self.per_visitor = per_visitor
        self.per_day = per_day
        self.day = None
        self.visitors = Counter()
        self.lock = Lock()

    def use(self, visitor):
        """Count one round, or return why it is not allowed."""
        with self.lock:
            today = self.today()
            if today != self.day:
                self.day = today
                self.visitors.clear()
            if self.visitors[visitor] >= self.per_visitor:
                return f"You have played your {self.per_visitor} rounds for today. Please come back tomorrow."
            if self.visitors.total() >= self.per_day:
                return "The stall has sold out for today. Please come back tomorrow."
            self.visitors[visitor] += 1
            return None

    def today(self):
        return datetime.now(INDIA).date()
