"""ภาวะเศรษฐกิจของโลกจำลอง: ดัชนีเป็นข้อมูลสาธารณะ ส่วนผลต่อแต่ละคนอยู่ในเฉลย"""
import math
from datetime import datetime

NUMBERS = ("recession", "wage_employee", "wage_self_employed", "price_food", "price_fuel", "price_other", "aid_per_adult")


class Economy:
    def __init__(self, cfg):
        self.e, self.occupations = cfg["economy"], cfg["world"]["occupations"]
        self.start = datetime.fromisoformat(cfg["world"]["start"])
        fixed = self.e["fixed_phase"]
        if fixed is not None and fixed not in self.e["phases"]:
            raise ValueError(f"ไม่รู้จัก phase: {fixed}")
        self._day = self._today = None

    def at(self, now):
        """ค่าทั้งหมดของวันนั้น; ช่วงต้นของแต่ละ phase ค่อย ๆ เปลี่ยนจาก phase ก่อนหน้า"""
        day = (now.date() - self.start.date()).days
        if day != self._day:
            self._day, self._today = day, self._compute(day)
        return self._today

    def _compute(self, day):
        phases, cycle = self.e["phases"], self.e["cycle"]
        if self.e["fixed_phase"]:
            name, mix, before = self.e["fixed_phase"], 1.0, self.e["fixed_phase"]
        else:
            first_round, left = day < sum(c["days"] for c in cycle), day % sum(c["days"] for c in cycle)
            for i, c in enumerate(cycle):
                if left < c["days"]:
                    break
                left -= c["days"]
            name = c["phase"]
            before = name if i == 0 and first_round else cycle[i - 1]["phase"]
            mix = min(1.0, (left + 1) / self.e["transition_days"])
        now = {k: phases[before][k] * (1 - mix) + phases[name][k] * mix for k in NUMBERS}
        now["phase"] = name
        now["cost"] = self.cost_factor(now)
        total = sum(o["weight"] * o["income"] for o in self.occupations.values())
        weight = sum(o["weight"] for o in self.occupations.values())
        earned = sum(o["weight"] * o["income"] * self.income_factor(k, now) for k, o in self.occupations.items())
        sizes = self.e["household_size_weights"]
        adults = sum(w * min(2, i + 1) for i, w in enumerate(sizes)) / sum(sizes)
        now["income"] = (earned + weight * adults * now["aid_per_adult"]) / total
        return now

    def public(self, now):
        t = self.at(now)
        return {"phase": t["phase"], "recession": round(t["recession"], 3), "income_index": round(t["income"], 4),
                "cost_index": round(t["cost"], 4), "fuel_index": round(t["price_fuel"], 4),
                "aid_per_adult": round(t["aid_per_adult"])}

    def cost_factor(self, t):
        s = self.e["expense_share"]
        return s["food"] * t["price_food"] + s["fuel"] * t["price_fuel"] + (1 - s["food"] - s["fuel"]) * t["price_other"]

    def income_factor(self, occupation, t):
        """รายได้ตามอาชีพ: ค่าจ้าง ผลของถดถอย และต้นทุนน้ำมันของคนที่ใช้น้ำมันทำงาน"""
        wage = t["wage_employee" if occupation in ("salaried", "government") else "wage_self_employed"]
        return (wage * (1 - self.e["recession_income_loss"][occupation] * t["recession"])
                * (1 - self.e["work_fuel_share"].get(occupation, 0) * (t["price_fuel"] - 1)))

    def collateral_factor(self, is_vehicle, t):
        return 1 - self.e["collateral_loss"]["vehicle" if is_vehicle else "property"] * t["recession"]

    def household(self, rng, occupation, normal_income, debt, t):
        """คืนข้อเท็จจริงทางการเงินของครัวเรือนผู้กู้ 1 ราย ใช้สูตรเดียวกันทั้งคนสุจริตและทุจริต"""
        e = self.e
        sizes = e["household_size_weights"]
        size = rng.choices(range(1, len(sizes) + 1), sizes)[0]
        income = normal_income * self.income_factor(occupation, t)
        shock = rng.random() < e["income_shock_rate"]["normal"] + e["income_shock_rate"]["recession"] * t["recession"]
        if shock:
            income *= 1 - e["income_shock_loss"]
        debt *= 1 + e["debt_growth"] * t["recession"]
        expenses = normal_income * e["expense_ratio"][occupation] * math.exp(rng.gauss(0, e["expense_sigma"])) * t["cost"]
        aid = min(2, size) * t["aid_per_adult"]
        slack = (income + aid - expenses - debt) / income
        pressure = 1 / (1 + math.exp((slack - e["pressure_midpoint"]) / e["pressure_scale"]))
        return {"size": size, "income": max(5000, income), "debt": debt, "expenses": expenses, "aid": aid,
                "shock": shock, "pressure": pressure}
