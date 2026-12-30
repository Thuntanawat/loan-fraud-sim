"""One duel: honest traffic plus a fraudulent customer against an officer."""
import copy
import heapq
import json
import os
import random
from collections import Counter, deque
from datetime import datetime, timedelta, timezone

from . import exam
from .customer import LearningCustomer, strategy_id
from .env import make_env
from .inventor import InventiveCustomer, signature
from .motive import MotivatedCustomer
from .officer import LearningOfficer
from .preventive import PreventiveOfficer
from .adaptive import AdaptiveOfficer
from .growing import GrowingOfficer
from .prudent import CODE as UNABLE, PrudentOfficer
from .rewarded import RewardedOfficer
from .growing import SIZE
from .rules import MESSAGES, RuleMakingOfficer

START = datetime(2027, 1, 4, 9, tzinfo=timezone(timedelta(hours=7)))
TURN_SECONDS = 60     # GUESS: a simulated company with one applicant a minute, day and night


def new_window():
    return {"cases": 0, "honest": 0, "honest_ineligible": 0, "honest_eligible": 0, "false_reject": 0,
            "false_alarm": 0,
            "fraud": 0, "fraud_approved": 0, "fraud_policy_reject": 0, "fraud_approved_gain": 0, "attempts": 0, "wins": 0, "win_attempts": 0,
            "customer_points": 0.0, "officer_points": 0.0, "officer_block_points": 0.0, "illicit_thb": 0, "check_cost_thb": 0,
            "used": {}, "used_approved": {}, "strategies_won": {}, "pressure": 0.0, "turns": 0, "phases": {}, "by_who": {}, "loans": 0, "defaults_early": 0, "turned_away": 0, "good_served": 0, "honest_over_limits": 0, "smaller": 0, "smaller_honest": 0, "smaller_defaults": 0, "good_loans": 0, "offers_made": 0, "offers_declined": 0, "asked_thb": 0, "defaults": 0, "defaults_honest": 0, "loans_honest": 0, "defaults_strategic": 0, "defaults_hardship": 0, "credit_loss_thb": 0, "profit_thb": 0, "lent_thb": 0, "good_payers": 0, "good_payers_refused": 0, "bad_payers": 0, "bad_payers_refused": 0, "combinations": {}, "combinations_won": {}, "ways": {}, "rule_hits": {}, "falsified": {}, "false_reject_by_rule": 0, "reasons": {}, "checks": {}}


def kpi(rows, targets):
    """The officer's targets and what it really achieved over some windows. Uses the hidden truth: for people only."""
    s = lambda k: sum(r[k] for r in rows)
    return [{"name": name, "target": targets[limit], "direction": limit[:3], "value": round(s(a) / max(1, s(b)), 4)} for name, limit, a, b in (
        ("false_suspicion", "max_false_suspicion", "false_alarm", "honest_eligible"),
        ("good_customers_served", "min_good_customers_served", "good_served", "honest"),
        ("fraud_slipped", "max_fraud_slipped", "fraud_approved", "fraud"),
        ("bad_debt_early", "max_bad_debt", "defaults_early", "loans"))]


def met(x):
    return x["value"] <= x["target"] if x["direction"] == "max" else x["value"] >= x["target"]


def knowledge(path):
    """(what the agents of an earlier run learned, name of that run) from its learned.json or checkpoint.json."""
    with open(path, encoding="utf-8") as f:
        old = json.load(f)
    if "duel" in old:       # a checkpoint: only what the agents know is taken over
        d = old["duel"]
        old = {"runs": [], **d, **d.get("before", {})}
        old["cases"] = d["cases"] + d.get("before", {}).get("cases", 0)
    return old, os.path.basename(os.path.dirname(os.path.abspath(path)))


class Duel:
    def __init__(self, cfg, env=None, customer=None, officer=None, sink=None):
        self.cfg = cfg
        self.env = env or make_env(cfg["environment"], cfg["seed"], cfg["world"])
        self.customer = customer or {"motivated": MotivatedCustomer, "inventive": InventiveCustomer, "basic": LearningCustomer}[cfg["customer"]["kind"]](cfg["customer"])
        self.customer.bind(self.env)
        self.officer = officer or {"growing": GrowingOfficer, "adaptive": AdaptiveOfficer, "prudent": PrudentOfficer, "preventive": PreventiveOfficer, "rewarded": RewardedOfficer, "rules": RuleMakingOfficer, "score": LearningOfficer}[cfg["officer"]["kind"]](cfg["officer"])
        self.officer.costs = dict(self.env.costs)
        self.officer.offer(self.env.costs)
        if hasattr(self.officer, "quote"):          # may offer other terms than those asked for
            self.officer.quote = self.env.quote if getattr(self.env, "offers", False) else None
        MESSAGES.update(getattr(self.env, "messages", {}))
        self.sink = sink
        self.turn = 0          # one honest applicant or one customer attempt
        self.cases = 0
        self.campaign, self.attempt = 1, 0
        self.audits = deque()  # truths the officer will learn later
        self.loans = []        # approved loans whose result is not known yet: (due, number, memo, defaulted)
        self.lent = 0
        self.before = {"cases": 0, "runs": []}     # earlier runs these agents learned in
        self.later = []        # frauds that only a default reveals: (due, number, memo)
        self.window, self.window_no = new_window(), 0
        self.month = []        # counts of the latest windows, for the targets
        self.rows = []         # finished windows not yet written out
        self.got_through = []  # approved frauds and what was false in them, the same: hidden truth, for people only

    # Worst-case price of the next turn, for agents that call a paid model.
    def next_cost(self):
        return sum(getattr(a, "max_cost_per_case_usd", 0.0) for a in (self.customer, self.officer)) * 2

    def take_cost(self):
        return sum(a.take_cost() for a in (self.customer, self.officer) if hasattr(a, "take_cost"))

    def judge(self, case, rng):
        """The officer's full handling of one case. Only the officer view is passed on."""
        app, aid, who = copy.deepcopy(case.app), case.app["application_id"], self.officer.name
        asked = app         # `app` may get a smaller loan below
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
            if hasattr(self.officer, "fit"):
                app, a = self.officer.fit(app, vers, a)
            if a["policy_failures"] or rnd == self.env.max_rounds:
                break       # an ordinary rule already says no, or time is up
            wanted = [k for k in self.officer.choose_checks(app, vers, a, rng) if k in self.env.costs]
            if not wanted and not a["missing_documents"]:
                break
            note("request_info", a, a["signals"] or [{"code": "EXTRA_CHECKS", "effect": "request_info", "message_th": "ขอตรวจสอบเพิ่มเติม",
                                                      "metric": None, "value": None, "threshold": None, "config_key": None}],
                 requested_checks=wanted, requested_documents=a["missing_documents"])
            app["documents"] += self.env.supply(case, a["missing_documents"], rng)
        outcome, score, reasons, feats = self.officer.decide(app, vers, a)
        rule = [r["code"] for r in a["policy_failures"]] or list(getattr(self.officer, "kept_rule", ()))
        self.loan = getattr(self.officer, "deal", None) or app["loan"]
        if a["missing_documents"] and not rule:      # company rule: no loan on an incomplete file
            rule = ["DOC_MISSING"]
            outcome, reasons = "reject", reasons + [dict(r, effect="reject") for r in a["signals"] if r["code"] == "DOC_MISSING"
                                                    and "DOC_MISSING" not in {x["code"] for x in reasons}]
        note(outcome, a, reasons or [{"code": "ALL_CHECKS_PASSED", "effect": "pass", "message_th": "ผ่านการตรวจสอบทั้งหมด",
                                      "metric": None, "value": None, "threshold": None, "config_key": None}],
             approved_amount=self.loan["requested_amount"] if outcome == "approve" else None, **({"approved_terms": self.loan} if outcome == "approve" and self.loan["requested_amount"] < asked["loan"]["requested_amount"] else {}),
             fraud_score=round(score, 4), score_threshold=self.officer.threshold, top_features=self.officer.explain(feats))
        return asked, vers, decisions, rule, self.officer.remember(feats, score, bool(rule))

    def step(self):
        """Plays one turn. All randomness comes from (seed, turn), so replays are exact."""
        rng = random.Random(f"{self.cfg['seed']}:{self.turn}")
        self.turn += 1
        plan = None
        economy = self.env.economy() if hasattr(self.env, "economy") else None
        normal = 1 - self.cfg["honest_share"]
        fraud_share = min(max(.9, normal), normal * self.customer.feel(economy))
        self.window["turns"] += 1
        self.window["pressure"] += getattr(self.customer, "now", 0.0)
        if economy:
            self.window["phases"][economy["phase"]] = self.window["phases"].get(economy["phase"], 0) + 1
        if rng.random() < 1 - fraud_share:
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
        got, kept, reasons_all, any_ok = 0, 0, [], False
        for case in cases:
            app, vers, decisions, rule, memo = self.judge(case, rng)
            ok, fraud = decisions[-1]["outcome"] == "approve", case.truth["is_fraud"]
            # Refusing these honest applicants is ordinary lending policy, not a false alarm.
            eligible = not fraud and not {"CREDIT_OVERDUE", "DOC_MISSING"} & set(rule) and self.env.eligible(case)
            unable = decisions[-1]["reasons"][0]["code"] == UNABLE
            loan, smaller = self.loan, ok and self.loan["requested_amount"] < case.app["loan"]["requested_amount"]
            w["offers_made"] += smaller
            if smaller and not self.env.accepts(case, loan):
                ok, no_thanks = False, True         # went elsewhere: neither a loan nor a refusal
            else:
                no_thanks = False
            w["offers_declined"] += no_thanks
            result = (self.env.repayment(case, loan) if ok and smaller else self.env.repayment(case)) if hasattr(self.env, "repayment") else None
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
                    if result:
                        kept += max(0, result[1]["kept_thb"])   # walked away with it, less what was repaid and seized
                    got += loan["requested_amount"]
                    # The lie paid off: the truth would have earned less money, or none.
                    w["fraud_approved_gain"] += self.env.entitled_amount(case) < loan["requested_amount"] * .99
                reasons_all += decisions[-1]["reasons"]
            else:
                w["honest"] += 1
                w["honest_ineligible"] += not eligible
                w["honest_eligible"] += eligible
                w["false_reject"] += eligible and not ok and not no_thanks
                w["turned_away"] += eligible and not ok and not rule and not no_thanks
                w["honest_over_limits"] += bool({r["code"] for r in decisions[-1]["reasons"]} & SIZE) or (ok and loan is not case.app["loan"] and smaller)
                w["good_served"] += bool(ok and result and not result[0]["defaulted"])
                # Taken for a fraudster: refused on suspicion alone, every ordinary lending rule being met.
                w["false_alarm"] += eligible and not ok and not rule and not unable and not no_thanks
                only = {r["code"] for r in decisions[-1]["reasons"]} == {"OFFICER_RULE"}
                w["false_reject_by_rule"] += eligible and only
            # Score of every case, for the charts. The officer itself is paid only for audited cases.
            o = self.cfg["officer"]
            earned = o["reward_blocked"] * (fraud and not ok)
            w["officer_block_points"] += earned
            w["officer_points"] += earned - o["cost_honest_refused"] * (eligible and not ok and not rule and not unable and not no_thanks) \
                - o["cost_per_1000_thb_checks"] * sum(v["cost_thb"] for v in vers) / 1000
            if fraud and hasattr(self.env, "falsified"):
                items = self.env.falsified(app, case.truth, vers)
                for it in items:
                    n = w["falsified"].setdefault(f'{it["item"]}|{it["method"]}', {"n": 0, "approved": 0, "gaps": {}, "checks": {}})
                    n["n"] += 1
                    n["approved"] += ok
                    if ok:
                        n["gaps"][it["gap"]] = n["gaps"].get(it["gap"], 0) + 1
                        for c, how in it["detection"].items():
                            seen = n["checks"].setdefault(c, {})
                            seen[how] = seen.get(how, 0) + 1
                if ok:
                    self.got_through.append({"case_no": self.cases, "application_id": app["application_id"], "case_id": case.truth["case_id"],
                                             "submitted_at": app["submitted_at"], "collateral_type": app["collateral"]["type"], "final_outcome": "approve", "items": items})
            hidden_until = None
            if result:
                seen, truth = result
                bad, watch = seen["defaulted"], self.cfg["loan_watch_months"]
                if ok:
                    w["loans"] += 1
                    w["lent_thb"] += loan["requested_amount"]
                    w["asked_thb"] += case.app["loan"]["requested_amount"]
                    w["smaller"] += smaller
                    w["smaller_honest"] += smaller and not fraud
                    w["smaller_defaults"] += smaller and bad
                    w["good_loans"] += not bad
                    w["defaults"] += bad
                    w["defaults_early"] += bad and seen["default_month"] <= watch
                    w["loans_honest"] += not fraud
                    w["defaults_honest"] += bad and not fraud
                    w["defaults_strategic"] += truth["default_type"] == "strategic"
                    w["defaults_hardship"] += truth["default_type"] == "hardship"
                    w["credit_loss_thb"] += truth["credit_loss_thb"]
                    w["profit_thb"] += truth["profit_thb"]
                    # Good and bad loans are judged at the same age. Learning of defaults as they happen, but of
                    # good loans only later, would make every new borrower look worse than the last.
                    early = bad and seen["default_month"] <= watch
                    due = (datetime.fromisoformat(app["submitted_at"]) + timedelta(days=30 * watch)).isoformat()
                    if hasattr(self.officer, "remember_loan"):
                        self.lent += 1
                        heapq.heappush(self.loans, (due, self.lent, self.officer.remember_loan(), early))
                    if fraud and set(case.truth["fraud_types"]) == {"strategic_default"}:
                        hidden_until = due
                # Of everyone the ordinary rules and the fraud score let through: who was turned away, and rightly?
                if ok or unable:
                    w["bad_payers" if bad else "good_payers"] += 1
                    w["bad_payers_refused" if bad else "good_payers_refused"] += unable
            # Approved loans reveal the truth later; only a sample of refusals is investigated.
            rate = self.cfg["audit_rate_approved"] if ok else self.cfg["audit_rate_rejected"]
            looked, found = rng.random() < rate, (fraud, eligible)
            if fraud and not ok and set(case.truth["fraud_types"]) == {"strategic_default"}:
                # No papers are false, so an investigation finds nothing: a plan not to pay stays in the head.
                found = False, self.env.eligible(case)
            if hidden_until:
                heapq.heappush(self.later, (hidden_until, self.cases, memo))
            elif looked:
                self.audits.append((self.cases + self.cfg["audit_delay_cases"], memo, *found, 1 / rate))
            if self.sink:
                self.sink.write(app, case.truth, vers, decisions, {
                    "eligible": self.env.eligible(case) if fraud else eligible, "campaign": self.campaign, "attempt": self.attempt if fraud else None, "repayment": result, "approved": ok, "declined": no_thanks,
                                                        "customer": self.customer.name + (":" + plan["who"] if plan.get("who") else "") if fraud else None})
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
                extra = max(0, got - entitled, kept)
                w["illicit_thb"] += int(extra)
                w["wins"] += 1
                w["win_attempts"] += self.attempt
                s = strategy_id(plan)
                w["strategies_won"][s] = w["strategies_won"].get(s, 0) + 1
            asked = max(1, sum(c.app["loan"]["requested_amount"] for c in cases))
            # Money beyond what the truth would have earned, plus a small prize for getting through.
            self.customer.learn(plan, any_ok, self.customer.worth(extra / asked, extra), reasons_all)
            if plan.get("who"):
                n = w["by_who"].setdefault(plan["who"], {"attempts": 0, "wins": 0, "illicit_thb": 0})
                n["attempts"] += 1
                n["wins"] += any_ok
                n["illicit_thb"] += int(extra)
            w["customer_points"] += self.customer.points
            cap = self.cfg["max_attempts_per_campaign"]
            if any_ok or (cap and self.attempt >= cap):
                self.campaign, self.attempt = self.campaign + 1, 0
                self.customer.give_up()
        now = cases[-1].app["submitted_at"] if len(cases) == 1 else min(c.app["submitted_at"] for c in cases)
        while self.loans and self.loans[0][0] <= now:
            _, _, memo, bad = heapq.heappop(self.loans)
            self.officer.learn_loan(memo, bad)
        while self.later and self.later[0][0] <= now:
            self.officer.learn(heapq.heappop(self.later)[2], True, False, 1.0)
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
                   window=self.window_no, pressure=round(w["pressure"] / max(1, w["turns"]), 4), total_cases=self.cases, cases_with_earlier_runs=self.before["cases"] + self.cases, strategies_won=top,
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
        if w["loans"]:      # only worlds where loans are repaid or not
            k = self.cfg["officer"]["kpi"]
            self.month = (self.month + [{x: w[x] for x in ("fraud_approved", "fraud", "false_alarm", "honest_eligible", "good_served", "honest", "defaults_early", "loans")}])[-k["windows"]:]
            row["kpi"] = kpi(self.month, k)
            row["kpi_met"] = all(map(met, row["kpi"]))
            if hasattr(self.officer, "standing"):       # what the officer itself believes, and whether it is alarmed
                row["officer_view"] = {**{x: round(v, 4) for x, v in self.officer.standing().items()}, "alert": self.officer.alert}
        self.rows.append(row)
        self.window, self.window_no = new_window(), self.window_no + 1

    def dump(self):
        return {"env": self.env.name, "env_state": self.env.dump(), "customer_name": self.customer.name, "officer_name": self.officer.name,
                "turn": self.turn, "cases": self.cases, "campaign": self.campaign, "attempt": self.attempt,
                "loans": self.loans, "later": self.later, "lent": self.lent, "month": self.month, "before": self.before, "audits": list(self.audits), "window": self.window, "window_no": self.window_no,
                "customer": self.customer.dump(), "officer": self.officer.dump()}

    def learned(self):
        """What both agents know, without the applications of the run or their hidden truth."""
        return {"customer_name": self.customer.name, "officer_name": self.officer.name, "env": self.env.name,
                "cases": self.before["cases"] + self.cases, "runs": self.before["runs"],
                "customer": self.customer.dump(), "officer": self.officer.without_names().dump()}

    def inherit(self, s, run):
        """Starts a new run with agents that carry on from what earlier ones learned, also older versions of them.
        Case numbers and the simulated company start afresh; `before` keeps count of what went before."""
        for agent, old in ((self.customer, s["customer"]), (self.officer, s["officer"])):
            agent.restore({**json.loads(json.dumps(agent.dump())), **old})
        if hasattr(self.officer, "base"):       # its own settings, not those the older one had moved to
            self.officer.cfg.update({k: self.officer.base[k] for k in self.officer.MOVING})
        self.customer.catch_up(self.env)
        self.officer = self.officer.without_names()
        self.before = {"cases": s["cases"], "runs": s["runs"] + [{"run": run, "cases": s["cases"] - sum(r["cases"] for r in s["runs"]), "customer": s["customer_name"],
                                                                 "officer": s["officer_name"], "environment": s["env"]}]}

    def restore(self, s):
        for key, have in (("env", self.env.name), ("customer_name", self.customer.name), ("officer_name", self.officer.name)):
            if s[key] != have:
                raise ValueError(f"saved run used {key}={s[key]}, now {have}; start a new state folder instead")
        self.turn, self.cases, self.campaign, self.attempt = s["turn"], s["cases"], s["campaign"], s["attempt"]
        self.audits = deque(tuple(a) for a in s["audits"])
        self.loans, self.later, self.lent = [tuple(x) for x in s["loans"]], [tuple(x) for x in s["later"]], s["lent"]
        self.before, self.month = s["before"], s.get("month", [])
        self.window, self.window_no = {**new_window(), **s["window"]}, s["window_no"]
        self.env.restore(s["env_state"])
        self.customer.restore(s["customer"])
        self.officer.restore(s["officer"])
