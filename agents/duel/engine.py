"""One duel: honest traffic plus a fraudulent customer against an officer."""
import copy
import random
from collections import Counter, deque
from datetime import datetime, timedelta, timezone

from . import exam
from .customer import LearningCustomer, strategy_id
from .env import CHECKS, make_env
from .inventor import InventiveCustomer, signature
from .officer import LearningOfficer
from .preventive import PreventiveOfficer
from .rewarded import RewardedOfficer
from .rules import MESSAGES, RuleMakingOfficer

START = datetime(2027, 1, 4, 9, tzinfo=timezone(timedelta(hours=7)))
TURN_SECONDS = 60     # GUESS: a simulated company with one applicant a minute, day and night


def new_window():
    return {"cases": 0, "honest": 0, "honest_ineligible": 0, "honest_eligible": 0, "false_reject": 0,
            "false_alarm": 0,
            "fraud": 0, "fraud_approved": 0, "fraud_policy_reject": 0, "fraud_approved_gain": 0, "attempts": 0, "wins": 0, "win_attempts": 0,
            "customer_points": 0.0, "officer_points": 0.0, "officer_block_points": 0.0, "illicit_thb": 0, "check_cost_thb": 0,
            "used": {}, "used_approved": {}, "strategies_won": {}, "combinations": {}, "combinations_won": {}, "ways": {}, "rule_hits": {}, "false_reject_by_rule": 0, "reasons": {}, "checks": {}}


class Duel:
    def __init__(self, cfg, env=None, customer=None, officer=None, sink=None):
        self.cfg = cfg
        self.env = env or make_env(cfg["environment"], cfg["seed"], cfg["world"])
        self.customer = customer or {"inventive": InventiveCustomer, "basic": LearningCustomer}[cfg["customer"]["kind"]](cfg["customer"])
        self.customer.bind(self.env)
        self.officer = officer or {"preventive": PreventiveOfficer, "rewarded": RewardedOfficer, "rules": RuleMakingOfficer, "score": LearningOfficer}[cfg["officer"]["kind"]](cfg["officer"])
        self.officer.costs = dict(self.env.costs)
        MESSAGES.update(getattr(self.env, "messages", {}))
        self.sink = sink
        self.turn = 0          # one honest applicant or one customer attempt
        self.cases = 0
        self.campaign, self.attempt = 1, 0
        self.audits = deque()  # truths the officer will learn later
        self.window, self.window_no = new_window(), 0
        self.rows = []         # finished windows not yet written out

    # Worst-case price of the next turn, for agents that call a paid model.
    def next_cost(self):
        return sum(getattr(a, "max_cost_per_case_usd", 0.0) for a in (self.customer, self.officer)) * 2

    def take_cost(self):
        return sum(a.take_cost() for a in (self.customer, self.officer) if hasattr(a, "take_cost"))

    def judge(self, case, rng):
        """The officer's full handling of one case. Only the officer view is passed on."""
        app, aid, who = copy.deepcopy(case.app), case.app["application_id"], self.officer.name
        vers, decisions, when = [], [], datetime.fromisoformat(app["submitted_at"])

        def note(outcome, a, reasons, **more):
            n = len(decisions) + 1
            decisions.append(dict({"decision_id": f"DEC-{aid[4:]}-{n}", "application_id": aid, "round": n,
                                   "decided_at": when.isoformat(timespec="seconds"), "decided_by": who, "outcome": outcome,
                                   "is_final": outcome != "request_info", "metrics": a["metrics"], "reasons": reasons,
                                   "requested_checks": [], "requested_documents": [], "approved_amount": None}, **more))
        wanted = list(dict.fromkeys(self.env.mandatory + self.officer.first_checks))
        for rnd in range(1, self.env.max_rounds + 1):
            new = [self.env.check(case, k, rnd, rng) for k in wanted]
            if rnd > 1:
                self.officer.saw(new)
            vers += new
            when = max([when] + [datetime.fromisoformat(v["completed_at"]) for v in new])
            a = self.env.assess(app, vers)
            if a["policy_failures"] or rnd == self.env.max_rounds:
                break       # an ordinary rule already says no, or time is up
            wanted = [k for k in self.officer.choose_checks(app, vers, a, rng) if k in CHECKS]
            if not wanted and not a["missing_documents"]:
                break
            note("request_info", a, a["signals"] or [{"code": "EXTRA_CHECKS", "effect": "request_info", "message_th": "ขอตรวจสอบเพิ่มเติม",
                                                      "metric": None, "value": None, "threshold": None, "config_key": None}],
                 requested_checks=wanted, requested_documents=a["missing_documents"])
            app["documents"] += self.env.supply(case, a["missing_documents"], rng)
        outcome, score, reasons, feats = self.officer.decide(app, vers, a)
        rule = [r["code"] for r in a["policy_failures"]]
        if a["missing_documents"] and not rule:      # company rule: no loan on an incomplete file
            rule = ["DOC_MISSING"]
            outcome, reasons = "reject", reasons + [dict(r, effect="reject") for r in a["signals"] if r["code"] == "DOC_MISSING"
                                                    and "DOC_MISSING" not in {x["code"] for x in reasons}]
        note(outcome, a, reasons or [{"code": "ALL_CHECKS_PASSED", "effect": "pass", "message_th": "ผ่านการตรวจสอบทั้งหมด",
                                      "metric": None, "value": None, "threshold": None, "config_key": None}],
             approved_amount=app["loan"]["requested_amount"] if outcome == "approve" else None,
             fraud_score=round(score, 4), score_threshold=self.officer.threshold, top_features=self.officer.explain(feats))
        return app, vers, decisions, rule, self.officer.remember(feats, score, bool(rule))

    def step(self):
        """Plays one turn. All randomness comes from (seed, turn), so replays are exact."""
        rng = random.Random(f"{self.cfg['seed']}:{self.turn}")
        self.turn += 1
        plan = None
        if rng.random() < self.cfg["honest_share"]:
            cases = self.env.honest(rng)
        else:
            plan = self.customer.propose(rng)
            self.attempt += 1
            cases = self.env.fraud(plan, strategy_id(plan), rng)
        if getattr(self.env, "needs_clock", False):
            # Simulated clock: replays must give the same dates, so the wall clock is not used.
            for case in cases:
                case.app["submitted_at"] = (START + timedelta(seconds=TURN_SECONDS * self.turn)).isoformat()
        w = self.window
        got, reasons_all, any_ok = 0, [], False
        for case in cases:
            app, vers, decisions, rule, memo = self.judge(case, rng)
            ok, fraud = decisions[-1]["outcome"] == "approve", case.truth["is_fraud"]
            # Refusing these honest applicants is ordinary lending policy, not a false alarm.
            eligible = not fraud and not {"CREDIT_OVERDUE", "DOC_MISSING"} & set(rule) and self.env.eligible(case)
            self.cases += 1
            w["cases"] += 1
            w["check_cost_thb"] += sum(v["cost_thb"] for v in vers)
            for v in vers:
                w["checks"][v["check_type"]] = w["checks"].get(v["check_type"], 0) + 1
            if fraud:
                w["fraud"] += 1
                w["fraud_approved"] += ok
                w["fraud_policy_reject"] += bool(rule)
                for t in case.truth["fraud_types"]:
                    w["used"][t] = w["used"].get(t, 0) + 1
                    w["used_approved"][t] = w["used_approved"].get(t, 0) + ok
                for r in decisions[-1]["reasons"]:
                    w["reasons"][r["code"]] = w["reasons"].get(r["code"], 0) + 1
                    if r["code"] == "OFFICER_RULE":
                        w["rule_hits"][r["config_key"]] = w["rule_hits"].get(r["config_key"], 0) + 1
                if ok:
                    any_ok = True
                    got += case.app["loan"]["requested_amount"]
                    # The lie paid off: the truth would have earned less money, or none.
                    w["fraud_approved_gain"] += self.env.entitled_amount(case) < case.app["loan"]["requested_amount"] * .99
                reasons_all += decisions[-1]["reasons"]
            else:
                w["honest"] += 1
                w["honest_ineligible"] += not eligible
                w["honest_eligible"] += eligible
                w["false_reject"] += eligible and not ok
                # Taken for a fraudster: refused on suspicion alone, every ordinary lending rule being met.
                w["false_alarm"] += eligible and not ok and not rule
                only = {r["code"] for r in decisions[-1]["reasons"]} == {"OFFICER_RULE"}
                w["false_reject_by_rule"] += eligible and only
            # Score of every case, for the charts. The officer itself is paid only for audited cases.
            o = self.cfg["officer"]
            earned = o["reward_blocked"] * (fraud and not ok)
            w["officer_block_points"] += earned
            w["officer_points"] += earned - o["cost_honest_refused"] * (eligible and not ok and not rule) \
                - o["cost_per_1000_thb_checks"] * sum(v["cost_thb"] for v in vers) / 1000
            # Approved loans reveal the truth later; only a sample of refusals is investigated.
            rate = self.cfg["audit_rate_approved"] if ok else self.cfg["audit_rate_rejected"]
            if rng.random() < rate:
                self.audits.append((self.cases + self.cfg["audit_delay_cases"], memo, fraud, eligible, 1 / rate))
            if self.sink:
                self.sink.write(app, case.truth, vers, decisions, {
                    "eligible": self.env.eligible(case) if fraud else eligible, "campaign": self.campaign, "attempt": self.attempt if fraud else None,
                                                        "customer": self.customer.name if fraud else None})
        if plan:
            w["attempts"] += 1
            sig = signature(plan)
            w["combinations"][sig] = w["combinations"].get(sig, 0) + 1
            if plan.get("way"):
                w["ways"][plan["way"]] = w["ways"].get(plan["way"], 0) + 1
            if any_ok:
                w["combinations_won"][sig] = w["combinations_won"].get(sig, 0) + 1
            extra = 0
            if any_ok:
                entitled = sum(self.env.entitled_amount(c) for c in cases)
                extra = max(0, got - entitled)
                w["illicit_thb"] += int(extra)
                w["wins"] += 1
                w["win_attempts"] += self.attempt
                s = strategy_id(plan)
                w["strategies_won"][s] = w["strategies_won"].get(s, 0) + 1
            asked = max(1, sum(c.app["loan"]["requested_amount"] for c in cases))
            c = self.cfg["customer"]
            # Money beyond what the truth would have earned, plus a small prize for getting through.
            self.customer.learn(plan, any_ok, c["reward_approved"] + c["reward_illicit"] * extra / asked, reasons_all)
            w["customer_points"] += self.customer.points
            cap = self.cfg["max_attempts_per_campaign"]
            if any_ok or (cap and self.attempt >= cap):
                self.campaign, self.attempt = self.campaign + 1, 0
        while self.audits and self.audits[0][0] <= self.cases:
            _, memo, fraud, eligible, weight = self.audits.popleft()
            self.officer.learn(memo, fraud, eligible, weight)
        if w["cases"] >= self.cfg["window_cases"]:
            self._close_window()

    def _close_window(self):
        w = self.window
        top = dict(Counter(w["strategies_won"]).most_common(5))
        rules = getattr(self.officer, "rules", [])
        row = dict(w, combinations=len(w["combinations"]), combinations_won=dict(Counter(w["combinations_won"]).most_common(8)),
                   different_combinations_won=len(w["combinations_won"]), new_combinations_won_so_far=getattr(self.customer, "first_wins", None),
                   rules_active=sum(r["state"] == "active" for r in rules), rules_on_trial=sum(r["state"] == "trial" for r in rules),
                   window=self.window_no, total_cases=self.cases, strategies_won=top,
                   customer_win_rate=round(w["fraud_approved"] / max(w["fraud"], 1), 4),
                   officer_win_rate=round(1 - w["fraud_approved"] / max(w["fraud"], 1), 4),
                   false_reject_rate=round(w["false_reject"] / max(w["honest_eligible"], 1), 4),
                   false_alarm_rate=round(w["false_alarm"] / max(w["honest_eligible"], 1), 4),
                   attempts_per_win=round(w["win_attempts"] / w["wins"], 2) if w["wins"] else None,
                   threshold=self.officer.threshold, customer_uses=self.customer.profile())
        # The first exam comes early, to show where the officer started.
        every = self.cfg["exam_every"]
        if every and (self.window_no == 0 or self.cases // every > (self.cases - w["cases"]) // every):
            row.update(exam.sit(self.cfg, self.officer))
        self.rows.append(row)
        self.window, self.window_no = new_window(), self.window_no + 1

    def dump(self):
        return {"env": self.env.name, "env_state": self.env.dump(), "customer_name": self.customer.name, "officer_name": self.officer.name,
                "turn": self.turn, "cases": self.cases, "campaign": self.campaign, "attempt": self.attempt,
                "audits": list(self.audits), "window": self.window, "window_no": self.window_no,
                "customer": self.customer.dump(), "officer": self.officer.dump()}

    def restore(self, s):
        for key, have in (("env", self.env.name), ("customer_name", self.customer.name), ("officer_name", self.officer.name)):
            if s[key] != have:
                raise ValueError(f"saved run used {key}={s[key]}, now {have}; start a new state folder instead")
        self.turn, self.cases, self.campaign, self.attempt = s["turn"], s["cases"], s["campaign"], s["attempt"]
        self.audits = deque(tuple(a) for a in s["audits"])
        self.window, self.window_no = s["window"], s["window_no"]
        self.env.restore(s["env_state"])
        self.customer.restore(s["customer"])
        self.officer.restore(s["officer"])
