import copy
import datetime
import json
import os
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from duel import config
from duel.budget import Budget
from duel.customer import LearningCustomer, RandomCustomer
from duel.engine import Duel
from duel.env import make_env
from duel.inventor import InventiveCustomer, signature
from duel import exam, trees
from duel.officer import LearningOfficer, RuleOfficer
from duel.preventive import PreventiveOfficer
from duel.adaptive import AdaptiveOfficer
from duel.growing import GrowingOfficer
from duel.engine import kpi
from duel.prudent import PrudentOfficer
from duel.rewarded import RewardedOfficer
from duel.rules import RuleMakingOfficer, fires
from duel.runner import Runner
from duel.motive import OWN_LIES, MotivatedCustomer, pressure

HAVE_SIM = os.path.isdir(os.path.join(ROOT, "..", "simulation", "loansim"))
ENVS = ["standin"] + ["loansim"] * HAVE_SIM


def cfg(**over):
    c = copy.deepcopy(config.DEFAULTS)
    c.update(environment="standin", record_to="jsonl", window_cases=200, checkpoint_every=200)
    c["limits"].update(max_cases_per_second=0)
    c["officer"]["max_false_alarm_rate"] = .05     # the bounds below were set for 5%
    for k, v in over.items():
        (c["limits"] if k in c["limits"] else c)[k] = v
    return c


def play(d, n):
    while d.cases < n:
        d.step()
    return d


def make_duel_customer(c):
    from duel.motive import MotivatedCustomer
    m = MotivatedCustomer(c)
    m.bind(make_env("standin", 1))
    return m


class SpyOfficer(GrowingOfficer):
    def choose_checks(self, app, *a):
        assert "is_fraud" not in json.dumps(app) and "true_" not in json.dumps(app) and "manipulations" not in json.dumps(app)
        return super().choose_checks(app, *a)

    def decide(self, app, vers, a):
        text = json.dumps([app, vers, a])
        assert "is_fraud" not in text and "true_" not in text and "strategy" not in text and "tactics" not in text and "CASE-" not in text
        return super().decide(app, vers, a)


class PaidCustomer(InventiveCustomer):
    max_cost_per_case_usd = 0.01
    pending = 0.0

    def propose(self, rng):
        self.pending += .01
        return super().propose(rng)

    def take_cost(self):
        c, self.pending = self.pending, 0.0
        return c


class TestDuel(unittest.TestCase):
    def test_officer_never_sees_truth(self):
        for env in ENVS:
            c = cfg(environment=env)
            play(Duel(c, officer=SpyOfficer(c["officer"])), 1500)

    def test_every_attempt_is_fraud_and_customer_retries_until_approved(self):
        d = Duel(cfg(honest_share=0.0))
        for _ in range(300):
            before = d.campaign, d.attempt
            wins = d.window["wins"]
            d.step()
            if d.window["wins"] > wins or d.window["cases"] == 0:
                continue
            self.assertEqual(d.campaign, before[0])
            self.assertEqual(d.attempt, before[1] + 1)

    def test_save_and_restore_is_exact(self):
        for env in ENVS:
            with self.subTest(env):
                a = play(Duel(cfg(environment=env)), 900)
                b = Duel(cfg(environment=env))
                b.restore(json.loads(json.dumps(a.dump())))
                play(a, 2500), play(b, 2500)
                self.assertEqual(json.dumps(a.dump()), json.dumps(b.dump()))

    def test_learning_beats_fixed_opponents_standin(self):
        self.learning_beats_fixed("standin")

    @unittest.skipUnless(HAVE_SIM, "simulation not found")
    def test_learning_beats_fixed_opponents_loansim(self):
        self.learning_beats_fixed("loansim")

    def learning_beats_fixed(self, env):
        def fraud_rate(cust, off):
            c = cfg(seed=5, environment=env, world="v1")
            d = play(Duel(c, customer=cust(c["customer"]), officer=off(c["officer"])), 16000)
            r = d.rows[-30:]
            return sum(x["fraud_approved"] for x in r) / sum(x["fraud"] for x in r), \
                sum(x["false_alarm"] for x in r) / sum(x["honest_eligible"] for x in r)
        rand_rule, _ = fraud_rate(RandomCustomer, RuleOfficer)
        learn_rule, _ = fraud_rate(LearningCustomer, RuleOfficer)
        learn_learn, wrong = fraud_rate(LearningCustomer, LearningOfficer)
        self.assertGreater(learn_rule, rand_rule + .1)
        self.assertLess(learn_learn, learn_rule - .1)
        self.assertLess(wrong, .07)

    def test_rules_prove_themselves_before_use_and_are_kept_under_the_limit(self):
        c = cfg(environment=ENVS[-1], seed=3)
        c["officer"]["sharper"].update(trees=20, trees_depth=3)
        d = play(Duel(c), 12000)
        o = d.officer
        events = {}
        for e in o.log:
            events.setdefault(e["rule"], []).append(e)
        self.assertTrue(any(e["event"] == "active" for e in o.log))
        for es in events.values():
            self.assertEqual(es[0]["event"], "trial")
            if len(es) > 1 and es[1]["event"] == "active":
                self.assertGreater(es[1]["at_audit"], es[0]["at_audit"])
                self.assertGreater(es[1]["fraud"], es[1]["honest"] * .6)
        r = d.rows[-30:]
        self.assertLess(sum(x["false_alarm"] for x in r) / sum(x["honest_eligible"] for x in r), .07)

    def test_rule_on_trial_changes_no_decision(self):
        c = cfg()
        a, b = Duel(c), Duel(c)
        rule = {"id": "R-0000", "if": [["bias", ">=", .5]], "state": "trial", "born": 0, "n": 0, "fraud": 0, "honest": 0, "saved": 0,
                "lost": 0, "watched": 0, "watched_honest": 0, "trial": None}
        self.assertTrue(fires(rule, {"bias": 1.0}))
        b.officer.rules.append(dict(rule))
        play(a, 250), play(b, 250)
        self.assertEqual(a.window, b.window)
        b.officer.rules[0]["state"] = "active"
        n = b.window["fraud_approved"], b.window_no
        for _ in range(60):
            b.step()
        self.assertEqual((b.window["fraud_approved"], b.window_no), n)

    def test_customer_tries_many_combinations_with_valid_plans(self):
        d = Duel(cfg(environment=ENVS[-1]))
        import random
        seen = set()
        for i in range(1500):
            plan = d.customer.propose(random.Random(i))
            self.assertTrue(plan["manipulations"])
            self.assertTrue(all(0 < m["intensity"] <= 1 and m["type"] in d.env.fraud_types for m in plan["manipulations"]))
            seen.add(signature(plan))
            d.customer.learn(plan, i % 3 == 0, .5, [{"code": "FRAUD_SCORE_HIGH"}])
        self.assertGreater(len(seen), 300)
        self.assertGreater(d.customer.first_wins, 100)

    def test_rewards_are_paid_for_the_right_things(self):
        c = cfg()
        o = RewardedOfficer(c["officer"])
        memo = {"f": {"bias": 1.0}, "s": .9, "rule": False, "hit": [], "alone": False, "amount": 1, "after": 1, "ids": [], "steps": [], "spent": 0}
        def paid(refused, fraud, rule=False):
            before = sum(o.earned.values())
            o.learn(dict(memo, no=refused, rule=rule), fraud, not fraud, 1)
            return round(sum(o.earned.values()) - before, 6)
        self.assertEqual(paid(True, True), 1)           # fraud refused
        self.assertEqual(paid(False, True), 0)          # fraud got through
        self.assertEqual(paid(True, False), -.5)        # honest applicant refused as a suspect
        self.assertEqual(paid(True, False, rule=True), 0)   # refused by an ordinary lending rule
        self.assertEqual(paid(False, False), 0)
        u = InventiveCustomer(c["customer"])
        plan = {"collateral_type": "car", "manipulations": [{"type": "double_pledge", "intensity": .5}], "tactics": {}, "way": "invent"}
        u.learn(plan, True, 1.5, [])
        self.assertAlmostEqual(u.points, 1.8)           # approved, half of the money illicit, new combination
        u.learn(plan, False, 0, [])
        self.assertEqual(u.points, -.05)

    def test_officer_learns_the_check_that_earns(self):
        """Refusals follow only when one check was made: reward alone must teach the officer to prefer it."""
        o = RewardedOfficer(cfg()["officer"])
        import random
        rng = random.Random(1)
        x = {"one": 1.0}
        for _ in range(4000):
            picks = [k for k in ("field_visit", "identity_check") if rng.random() < .5]
            o.learn({"f": {"bias": 1.0}, "s": .5, "rule": False, "hit": [], "alone": False, "amount": 1, "after": 1, "ids": [], "spent": 0,
                     "no": "field_visit" in picks, "steps": [(x, {"field_visit": .5, "identity_check": .5}, picks)]}, True, False, 1)
        self.assertGreater(o.lean_to["field_visit"]["one"], abs(o.lean_to["identity_check"].get("one", 0)) + 1)

    def test_known_customer_is_no_longer_a_suspect(self):
        o = PreventiveOfficer(cfg()["officer"])
        env = make_env(ENVS[-1], 1)
        import random
        rng = random.Random(1)
        case = env.honest(rng)[0]
        vers = [env.check(case, k, 1, rng) for k in env.mandatory]
        def look(audit):
            o.file = {"APP-old": {"sent": case.app["submitted_at"], "closed": case.app["submitted_at"], "score": .1, "refused": False, "audit": audit}}
            for v in vers:
                if v["check_type"] == "internal_duplicate_search":
                    v.update(result="fail", findings={"matches": ["APP-old"], "matched_on": {"APP-old": ["person", "contact"]}})
            return o.feats(case.app, vers, env.assess(case.app, vers))
        self.assertIn("known_customer", look(False))
        self.assertFalse([k for k in look(False) if k.startswith("again") or "DUPLICATE" in k or "internal_duplicate" in k])
        for audit in (None, True):
            self.assertIn("again", look(audit))
            self.assertNotIn("known_customer", look(audit))
        self.assertEqual(look(True)["again_was_fraud"], 1)
        o.file = {}
        case.app["applicant"]["national_id"] += "x"
        self.assertEqual(o.feats(case.app, vers, env.assess(case.app, vers))["again_not_on_file"], 1)

    def test_trees_learn_what_a_line_cannot(self):
        import random
        rng = random.Random(2)
        rows = [{"a": rng.random(), "b": rng.random()} for _ in range(2000)]
        ys = [float((r["a"] > .5) != (r["b"] > .5)) for r in rows]
        forest = trees.fit(rows, ys, [1.0] * 2000, [0.0] * 2000, 1, trees=40, depth=3)
        self.assertEqual(forest, trees.fit(rows, ys, [1.0] * 2000, [0.0] * 2000, 1, trees=40, depth=3))
        right = 0
        for _ in range(500):
            r = {"a": rng.random(), "b": rng.random()}
            right += (trees.total(forest, r) > 0) == ((r["a"] > .5) != (r["b"] > .5))
        self.assertGreater(right, 450)

    def test_exam_changes_nothing_and_repeats(self):
        c = cfg(environment=ENVS[-1], exam_every=0, exam_cases=400)
        d = play(Duel(c), 1500)
        before = json.dumps(d.dump())
        first = exam.sit(c, d.officer)
        self.assertEqual(first, exam.sit(c, d.officer))
        self.assertEqual(before, json.dumps(d.dump()))
        # Another officer, one that asks for other checks, meets the same number of frauds and honest people.
        other = exam.sit(c, RewardedOfficer(c["officer"]))
        self.assertEqual(first["exam_fraud"], other["exam_fraud"])

    def test_identity_is_checked_on_every_case(self):
        d = Duel(cfg(environment=ENVS[-1]))
        for _ in range(100):
            d.step()
        self.assertGreaterEqual(d.window["checks"]["identity_check"], d.window["cases"])

    def test_without_pressure_the_customer_is_unchanged(self):
        for env in ENVS:
            runs = []
            for kind in ("inventive", "motivated"):
                c = cfg(environment=env)
                c["customer"]["kind"] = kind
                c["customer"]["motive"]["restless"] = 0.0
                d = Duel(c)
                d.env.economy = lambda: {"phase": "normal", "income_index": 1.1, "cost_index": 1.05, "recession": 0.0}
                runs.append([(r["fraud"], r["fraud_approved"], r["customer_points"]) for r in play(d, 1500).rows])
            self.assertEqual(*runs)

    def test_pressure_brings_more_fraud_and_people_in_need(self):
        c = cfg(environment=ENVS[-1])
        m = c["customer"]["motive"]
        hard = {"phase": "recession", "income_index": 1.0, "cost_index": 1.3, "recession": 1.0}
        self.assertEqual(pressure(hard, m), 1)
        self.assertEqual(pressure(None, m), 0)
        self.assertGreater(pressure(dict(hard, cost_index=1.1, recession=0), m), pressure(dict(hard, cost_index=1.1, income_index=1.05, recession=0), m))
        d, plans = Duel(c), []
        d.env.economy = lambda: hard
        propose = d.customer.propose
        d.customer.propose = lambda rng: plans.append(propose(rng)) or plans[-1]
        for _ in range(2000):
            d.step()
        self.assertAlmostEqual(len(plans) / 2000, .45, delta=.04)
        self.assertGreater(len({signature(p) for p in plans}), 300)
        need = [p for p in plans if p["who"] == "in_need"]
        # The first attempt of a campaign is still a calm one; despair comes with refusals.
        first = [p for i, p in enumerate(plans) if p["who"] == "in_need" and p["refused"] == 0]
        self.assertGreater(max(len(p["manipulations"]) for p in need), 2)
        self.assertFalse({x["type"] for p in need for x in p["manipulations"]} <= set(OWN_LIES))
        self.assertGreater(len(need), 100)
        for p in first:
            self.assertLessEqual(len(p["manipulations"]), 2)
            self.assertTrue({x["type"] for x in p["manipulations"]} <= {*OWN_LIES, "vehicle_ring"})
        u = MotivatedCustomer(c["customer"])
        calm = u.worth(.5, 1e5)
        u.feel(hard)
        self.assertGreater(u.worth(.5, 1e5), calm)
        self.assertLess(u.fail_cost, c["customer"]["attempt_cost"])

    def test_new_run_carries_on_from_what_older_agents_learned(self):
        """Version 4 agents from another world hand over to today's: knowledge stays, names and cases do not."""
        c = cfg(environment=ENVS[-1], world="v2_1", exam_every=0)
        c["officer"]["kind"], c["customer"]["kind"] = "preventive", "inventive"
        old = play(Duel(c), 3000)
        new = Duel(cfg(environment=ENVS[-1], exam_every=0))
        new.inherit(json.loads(json.dumps(old.learned())), "v4")
        self.assertEqual(new.officer.model.w, old.officer.model.w)
        self.assertEqual(new.officer.seen, old.officer.seen)
        self.assertEqual(new.officer.file, {})
        self.assertEqual(new.customer.archive, old.customer.archive)
        self.assertEqual(set(new.customer.logit), set(new.env.fraud_types))
        self.assertEqual((new.cases, new.before["cases"], new.before["runs"][0]["run"]), (0, old.cases, "v4"))
        play(new, 1000)
        self.assertEqual(new.rows[-1]["cases_with_earlier_runs"], old.cases + new.rows[-1]["total_cases"])
        self.assertNotIn("true_", json.dumps(new.learned()["officer"]))

    @unittest.skipUnless(HAVE_SIM, "simulation not found")
    def test_officer_hears_of_a_default_only_when_it_is_old_enough(self):
        d = Duel(cfg(environment="loansim", exam_every=0))
        heard, due = [], []
        d.officer.learn_loan = lambda memo, bad: heard.append(d.env.economy and d.env.sim.now())
        for _ in range(1500):
            d.step()
            due = [x[0] for x in d.loans]
        self.assertEqual(heard, [])         # a few weeks in, no loan is six months old
        self.assertGreater(len(due), 300)
        first = datetime.datetime.fromisoformat(min(due))
        self.assertGreater((first - datetime.datetime.fromisoformat("2027-01-04T08:00:00+07:00")).days, 178)
        self.assertGreater(sum(r["defaults"] for r in d.rows), 0)

    @unittest.skipUnless(HAVE_SIM, "simulation not found")
    def test_every_approved_fraud_is_explained_and_the_officer_never_sees_it(self):
        d = play(Duel(cfg(environment="loansim", exam_every=0)), 2000)
        self.assertEqual(len(d.got_through), sum(r["fraud_approved"] for r in d.rows) + d.window["fraud_approved"])
        self.assertTrue(any(x["is_document"] for r in d.got_through for x in r["items"]))
        self.assertNotIn("falsif", json.dumps(d.officer.dump()))

    @unittest.skipUnless(HAVE_SIM, "simulation not found")
    def test_ring_lends_vehicles_only_and_the_officer_can_ask_the_previous_owner(self):
        d = Duel(cfg(environment="loansim", exam_every=0))
        self.assertIn("previous_owner_check", d.officer.first_checks)
        plans, propose = [], d.customer.propose
        d.customer.propose = lambda rng: plans.append(propose(rng)) or plans[-1]
        play(d, 3000)
        ring = [p for p in plans if any(m["type"] == "vehicle_ring" for m in p["manipulations"])]
        self.assertEqual({p["who"] for p in ring}, {"professional", "in_need"})
        self.assertFalse({p["collateral_type"] for p in ring} & {"land", "housing"})
        self.assertGreater(sum(r["checks"].get("previous_owner_check", 0) for r in d.rows), 2000)
        old = Duel(cfg(environment="loansim", world="v3", exam_every=0))        # a lender without that check
        self.assertNotIn("previous_owner_check", old.officer.first_checks + old.officer.checks)

    def test_officer_acts_before_a_target_is_missed(self):
        c = cfg()["officer"]
        o, k = AdaptiveOfficer(c), c["kpi"]

        def after(slip, turned):
            o.audited.clear()
            o.audited.extend([(True, False, i >= slip * 1000, 1.0, False) for i in range(1000)] + [(False, True, i < turned * 1000, 1.0, False) for i in range(1000)])
            o._steer()
            return o.alert, o.cfg["max_false_alarm_rate"], o.cfg["limit_used"]
        limit = c["max_false_alarm_rate"]
        self.assertEqual(after(.05, .05), (False, limit, c["limit_used"]))
        self.assertEqual(after(k["max_fraud_slipped"] * .97, .05), (True, limit, k["alert_limit_used"]))
        alert, room, used = after(.05, k["max_good_turned_away"] * 1.3)
        self.assertFalse(alert)
        self.assertLess(room, limit)            # too many good customers turned away: it eases off
        self.assertLessEqual(max(after(1, 0)[1], after(1, 1)[1]), limit)        # never above the limit people set
        self.assertEqual([x["value"] for x in kpi([{"fraud_approved": 1, "fraud": 10, "false_alarm": 0, "honest_eligible": 5, "good_served": 4, "honest": 8, "defaults_early": 2, "loans": 4}], k)], [0, .5, .1, .5])

    @unittest.skipUnless(HAVE_SIM, "simulation not found")
    def test_smaller_loans_fit_the_ordinary_rules_and_old_worlds_have_none(self):
        d, seen = Duel(cfg(environment="loansim", exam_every=0)), []
        judge = d.judge

        def noted(case, rng):
            out = judge(case, rng)
            seen.append((case.app["loan"], out[0]["loan"], out[2][-1], d.loan))
            if out[2][-1]["outcome"] == "approve":
                self.assertEqual(d.env.quote(out[0], out[1], d.loan["requested_amount"])[1]["policy_failures"], [])
            return out
        d.judge = noted
        play(d, 3000)
        cut = [(want, dec, loan) for want, kept, dec, loan in seen if dec["outcome"] == "approve" and loan["requested_amount"] < want["requested_amount"]]
        self.assertGreater(len(cut), 50)
        self.assertTrue(all(want == kept for want, kept, _, _ in seen))         # the file keeps what was asked for
        for want, dec, loan in cut:
            self.assertGreaterEqual(loan["requested_amount"], .4 * want["requested_amount"] - 1000)
            self.assertEqual((dec["approved_amount"], dec["approved_terms"]), (loan["requested_amount"], loan))
        n = lambda k: sum(r[k] for r in d.rows) + d.window[k]
        self.assertEqual((n("offers_made"), n("smaller")), (len(cut), len(cut) - n("offers_declined")))
        self.assertGreater(n("offers_declined"), 0)
        self.assertEqual(n("loans"), sum(dec["outcome"] == "approve" for _, _, dec, _ in seen) - n("offers_declined"))
        old = play(Duel(cfg(environment="loansim", world="v5", exam_every=0)), 1500)
        self.assertEqual(sum(r["offers_made"] for r in old.rows), 0)

    def test_professional_turns_to_new_schemes_when_the_old_ones_stop_paying(self):
        c = cfg()["customer"]
        cust = make_duel_customer(c)
        import random
        rng = random.Random(1)
        cust.lately, cust.usually, cust.who = .1, .4, "professional"
        cust.propose(rng)
        self.assertEqual(cust.desperate, 1.0)
        cust.lately, cust.who = .4, "professional"
        cust.propose(rng)
        self.assertEqual(cust.desperate, 0.0)

    def test_refusal_for_repayment_risk_is_not_an_accusation(self):
        o = PrudentOfficer(cfg()["officer"])
        env = make_env(ENVS[-1], 3, "v3")
        import random
        rng, codes = random.Random(1), []
        o.threshold, o.limit = 2.0, 0.0
        for _ in range(200):
            case = env.honest(rng)[0]
            vers = [env.check(case, k, 1, rng) for k in env.mandatory]
            a = env.assess(case.app, vers)
            out = o.decide(case.app, vers, a)
            if not a["policy_failures"]:
                codes.append(out[2][0]["code"] if out[2] else "approved")
                self.assertEqual(o.remember(out[3], out[1], False)["rule"], codes[-1] == "REPAYMENT_RISK")
        self.assertEqual(set(codes), {"REPAYMENT_RISK", "approved"})     # the approved ones are probes
        self.assertLess(codes.count("approved") / len(codes), .15)

    def test_budget_never_passed(self):
        clock = [datetime.datetime(2027, 1, 1)]
        b = Budget(.05, .08, now=lambda: clock[0])
        n = 0
        while b.check(.01) == "ok":
            b.add(.01)
            n += 1
        self.assertEqual((n, b.check(.01)), (5, "wait"))
        clock[0] = datetime.datetime(2027, 1, 2)
        while b.check(.01) == "ok":
            b.add(.01)
        self.assertEqual(b.check(.01), "stop")
        self.assertLessEqual(b.spent, .08 + 1e-9)

    def test_paid_agent_stops_at_limit_and_default_allows_no_spending(self):
        for total, day in ((0.0, 0.0), (.5, 10.0)):
            with tempfile.TemporaryDirectory() as t:
                c = cfg(max_cost_usd_total=total, max_cost_usd_per_day=day)
                r = Runner(t, c, lambda c, e: Duel(c, e, customer=PaidCustomer(c["customer"])))
                self.assertEqual(r.run(), "stopped_cost_limit")
                self.assertLessEqual(r.budget.spent, total)
                r.lock.close()

    def test_unknown_config_key_is_refused(self):
        with self.assertRaises(ValueError):
            config.merge(config.DEFAULTS, {"limits": {"max_cost": 1}})


class TestProcess(unittest.TestCase):
    def cli(self, *a):
        return subprocess.run([sys.executable, "-m", "duel", *a], cwd=ROOT, capture_output=True, text=True, timeout=300)

    def status(self, state):
        return json.loads(self.cli("status", "--state", state).stdout)

    def wait(self, state, cases):
        end = time.time() + 30
        while time.time() < end:
            if os.path.exists(os.path.join(state, "status.json")) and self.status(state)["cases"] >= cases:
                return
            time.sleep(.1)
        self.fail("no progress")

    def test_kill_restart_stop_jsonl(self):
        self.interrupted_equals_clean("jsonl", "standin")

    def test_kill_restart_stop_knowledge(self):
        if not os.path.isdir(os.path.join(ROOT, "..", "knowledge", "loankb")):
            self.skipTest("knowledge database code not found")
        self.interrupted_equals_clean("knowledge", ENVS[-1])

    def interrupted_equals_clean(self, record_to, env):
        """kill -9 twice, restart, and compare with a run that was never interrupted."""
        with tempfile.TemporaryDirectory() as t:
            c = {"environment": env, "record_to": record_to, "record_share": .3, "window_cases": 200, "checkpoint_every": 200,
                 "limits": {"max_cases_per_second": 700, "max_cases": 6000}}
            conf = os.path.join(t, "c.json")
            with open(conf, "w") as f:
                json.dump(c, f)
            broken, clean = os.path.join(t, "broken", "run"), os.path.join(t, "clean", "run")   # same name = same run_id
            for target in (1000, 2500):
                self.assertIn("started", self.cli("start", "--state", broken, "--config", conf).stdout)
                self.wait(broken, target)
                self.assertNotEqual(self.cli("start", "--state", broken, "--config", conf).returncode, 0)  # only one at a time
                os.kill(self.status(broken)["pid"], signal.SIGKILL)
                time.sleep(.2)
                self.assertIn("not_running", self.status(broken)["state"])
            self.cli("start", "--state", broken, "--config", conf)
            self.wait(broken, 3500)
            self.cli("stop", "--state", broken)
            end = time.time() + 10
            while self.status(broken)["state"] != "stopped" and time.time() < end:
                time.sleep(.1)
            self.assertEqual(self.status(broken)["state"], "stopped")
            self.assertIn("stopped by the owner", self.cli("serve", "--state", broken, "--config", conf).stdout)
            with open(conf, "w") as f:
                json.dump(dict(c, limits={"max_cases_per_second": 0, "max_cases": 6000}), f)
            self.cli("start", "--foreground", "--state", broken, "--config", conf)
            self.cli("start", "--foreground", "--state", clean, "--config", conf)
            read = lambda d, f: [{k: v for k, v in json.loads(x).items() if k != "at"} for x in open(os.path.join(d, f), encoding="utf-8")]
            self.assertEqual(read(broken, "metrics.jsonl"), read(clean, "metrics.jsonl"))
            self.assertGreater(len(read(clean, "metrics.jsonl")), 25)
            if record_to == "knowledge":
                def rows(d):
                    con = sqlite3.connect(os.path.join(d, "knowledge.db"))
                    con.execute("UPDATE obs_application SET run_id = run_id")   # the file is healthy and writable
                    q = lambda s: con.execute(s).fetchall()
                    out = (q("SELECT result, SUM(n), SUM(n_kept) FROM kn_rollup GROUP BY 1 ORDER BY 1"),
                           q("SELECT application_id FROM obs_application ORDER BY 1"))
                    con.close()
                    return out
                self.assertEqual(rows(broken), rows(clean))
                self.assertGreaterEqual(sum(r[1] for r in rows(clean)[0]), 6000)
                return
            for f in ("officer/applications.jsonl", "officer/decisions.jsonl", "truth/ground_truth.jsonl"):
                self.assertEqual(read(broken, f), read(clean, f), f)


if __name__ == "__main__":
    unittest.main()
