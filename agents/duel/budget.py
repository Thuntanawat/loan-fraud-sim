"""Money limit for agents that call a paid model. The built-in learners cost nothing."""
from datetime import datetime, timedelta, timezone

BKK = timezone(timedelta(hours=7))


class Budget:
    def __init__(self, per_day, total, now=None):
        self.per_day, self.total = per_day, total
        self.now = now or (lambda: datetime.now(BKK))
        self.day, self.day_spent, self.spent = "", 0.0, 0.0

    def _roll(self):
        d = self.now().strftime("%Y-%m-%d")
        if d != self.day:
            self.day, self.day_spent = d, 0.0

    def check(self, worst_case):
        """'ok', 'wait' (today's limit reached) or 'stop' (total limit reached).

        Asked before a case with its worst-case price, so a limit is never passed."""
        if worst_case <= 0:
            return "ok"
        self._roll()
        if self.spent + worst_case > self.total or worst_case > self.per_day:
            return "stop"
        return "wait" if self.day_spent + worst_case > self.per_day else "ok"

    def add(self, usd):
        self._roll()
        self.day_spent += usd
        self.spent += usd

    def dump(self):
        return {"day": self.day, "day_spent": self.day_spent, "spent": self.spent}

    def restore(self, s):
        self.day, self.day_spent, self.spent = s["day"], s["day_spent"], s["spent"]
