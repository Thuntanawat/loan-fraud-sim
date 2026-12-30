import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from loansim import BaselineOfficer, LoanSim, assess, describe_falsification, fraud_types, load_config, loan_terms, process_application, run_batch
from loansim.codes import CHECK_TYPES, COLLATERAL_TYPES, FRAUD_TYPES, FRAUD_TYPES_V2, FRAUD_TYPES_V3, FRAUD_TYPES_V5, MESSAGES
from loansim.finance import installment, irr


@pytest.fixture(scope="module", params=[None, "v2", "v2_1", "v3", "v4", "v5", "v6"])
def batch(request):
    data = run_batch(1500, 0.4, BaselineOfficer, load_config(profile=request.param), seed=3)
    data["fraud_types"] = fraud_types(load_config(profile=request.param))
    return data


def shape(x):
    """โครงสร้างของ record โดยไม่สนค่า"""
    if isinstance(x, dict):
        return {k: shape(v) for k, v in x.items()}
    return "list" if isinstance(x, list) else "scalar"


def test_finance_known_values():
    assert installment(100_000, 0.12, 12) == pytest.approx(8884.88, abs=0.01)
    assert irr(100_000, 8884.88, 12) == pytest.approx(0.12, abs=1e-4)
    assert irr(98_000, 8884.88, 12) > 0.15          # ค่าธรรมเนียมทำให้ต้นทุนจริงสูงขึ้น
    assert irr(100_000, 1000, 12) == 0.0


def test_batch_covers_everything(batch):
    assert {a["collateral"]["type"] for a in batch["applications"]} == set(COLLATERAL_TYPES)
    assert {t for g in batch["ground_truth"] for t in g["fraud_types"]} == set(batch["fraud_types"])
    assert {o["result"] for o in batch["outcomes"]} == {"fraud_approved", "fraud_blocked", "good_approved", "good_rejected"}
    assert {d["outcome"] for d in batch["decisions"]} == {"approve", "reject", "request_info"}
    finals = [d["application_id"] for d in batch["decisions"] if d["is_final"]]
    assert sorted(finals) == sorted(a["application_id"] for a in batch["applications"])
    assert all(d["reasons"] and r["code"] in MESSAGES for d in batch["decisions"] for r in d["reasons"])


def test_officer_side_has_no_truth(batch):
    text = json.dumps([batch[k] for k in ("applications", "documents_added", "verifications", "decisions", "repayments")])
    for word in ("is_fraud", "fraud_types", "manipulations", "strategy_id", "case_id", "true_", "CASE-", "tactics", "default_type", "would_default", *FRAUD_TYPES, *FRAUD_TYPES_V2, *FRAUD_TYPES_V3, *FRAUD_TYPES_V5, "RING-"):
        assert word not in text, word


def test_fraud_and_honest_records_look_alike(batch):
    fraud = {g["application_id"]: g["is_fraud"] for g in batch["ground_truth"]}
    groups = {True: [], False: []}
    for a in batch["applications"]:
        groups[fraud[a["application_id"]]].append(a)
    def shapes(apps):
        return {json.dumps(shape(a), sort_keys=True) for a in apps}
    assert shapes(groups[True]) == shapes(groups[False])
    for get in (lambda a: a["loan"]["term_months"], lambda a: a["submitted_at"][11:13], lambda a: a["channel"], lambda a: a["branch_id"]):
        assert {get(a) for a in groups[True]} <= {get(a) for a in groups[False]}


def test_terms_do_not_predict_fraud(batch):
    """ระยะผ่อนไม่เกี่ยวกับแผนทุจริตใด ต้องเดาเฉลยไม่ได้ (AUC ใกล้ 0.5)"""
    fraud = {g["application_id"]: g["is_fraud"] for g in batch["ground_truth"]}
    terms = {True: [], False: []}
    for a in batch["applications"]:
        terms[fraud[a["application_id"]]].append(a["loan"]["term_months"])
    wins = sum((x > y) + 0.5 * (x == y) for x in terms[True] for y in terms[False])
    assert abs(wins / len(terms[True]) / len(terms[False]) - 0.5) < 0.05


def test_officer_modules_do_not_import_world():
    for name in ("policy", "officer"):
        with open(os.path.join(ROOT, "loansim", name + ".py"), encoding="utf-8") as f:
            lines = [x for x in f if x.startswith(("import", "from"))]
        assert not any("world" in x or "runner" in x for x in lines)


def test_same_seed_same_result_across_processes():
    code = ("import sys,json,hashlib; sys.path.insert(0, sys.argv[1]); from loansim import *;"
            "print(hashlib.md5(json.dumps(run_batch(200,.4,BaselineOfficer,seed=5)).encode()).hexdigest())")
    outs = {subprocess.run([sys.executable, "-c", code, ROOT], capture_output=True, text=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": h}).stdout for h in ("1", "2")}
    assert len(outs) == 1


def test_approvals_respect_policy(batch):
    p = load_config()["policy"]
    col = {a["application_id"]: a["collateral"]["type"] for a in batch["applications"]}
    for d in batch["decisions"]:
        if d["outcome"] == "approve":
            c, m = col[d["application_id"]], d["metrics"]
            assert m["ltv"] <= p["ltv_max"][c] + 1e-4 and m["irr"] <= p["rate_cap"][c] + 2e-4
            assert m["dsr"] <= p["dsr_max"]["above_split"] + 1e-4


def test_verification_is_stable_and_all_types_run():
    sim = LoanSim(seed=1)
    app, _ = sim.honest_application()
    for check in CHECK_TYPES:
        first = sim.verify(app["application_id"], check, 1)
        if first["result"] != "inconclusive":
            assert sim.verify(app["application_id"], check, 2)["findings"] == first["findings"]


def test_double_pledge_visible_only_after_sync():
    sim = LoanSim(seed=2)
    apps, truths = sim.fraud_applications([{"type": "double_pledge", "intensity": 1.0}], "agent:x", "S1", collateral_type="car")
    assert len(apps) == 4 and len({t["case_id"] for t in truths}) == 1 and truths[0]["strategy_id"] == "S1"
    last = max(apps, key=lambda a: a["submitted_at"])["application_id"]
    assert sim.verify(last, "internal_duplicate_search", 1)["result"] == "pass"
    later = sim.verify(last, "internal_duplicate_search", 2)
    assert len(later["findings"]["matches"]) == 3
    assert "collateral" in later["findings"]["matched_on"][later["findings"]["matches"][0]]


def test_caller_cannot_change_world_through_returned_records():
    sim = LoanSim(seed=4)
    app, truth = sim.honest_application()
    truth["is_fraud"], truth["true_monthly_income"] = True, 1
    app["applicant"]["declared_monthly_income"] = 10**9
    rec = sim._records[app["application_id"]]
    assert rec["truth"]["is_fraud"] is False and rec["app"]["applicant"]["declared_monthly_income"] < 10**7


def test_bad_plans_are_rejected():
    sim = LoanSim()
    for bad in ([], [{"type": "nope", "intensity": 0.5}], [{"type": "double_pledge", "intensity": 2}],
                [{"type": "double_pledge", "intensity": 0.1}, {"type": "double_pledge", "intensity": 0.2}]):
        with pytest.raises(ValueError):
            sim.fraud_applications(bad)


def test_retention_bounds_memory():
    cfg = load_config()
    cfg["world"]["retention"] = 50
    sim, officer = LoanSim(cfg, 1), BaselineOfficer(cfg, 1)
    for i in range(300):
        app = sim.honest_application()[0] if i % 2 else sim.fraud_applications([{"type": "nominee_borrower", "intensity": 1}])[0][0]
        process_application(sim, officer, app)
    assert len(sim._records) == 50 and len(sim._index) <= 150


def test_assess_reports_policy_without_fraud_verdict():
    sim = LoanSim(seed=9)
    app, _ = sim.honest_application(collateral_type="pickup")
    app["loan"]["requested_amount"] = 10**7
    a = assess(app, [], sim.cfg)
    assert "LTV_OVER_LIMIT" in {f["code"] for f in a["policy_failures"]}
    assert set(a) == {"metrics", "policy_failures", "signals", "adverse", "missing_documents"}


@pytest.mark.parametrize("profile", [None, "v2", "v2_1", "v3", "v4", "v5", "v6"])
def test_checkpoint_resumes_exactly(profile):
    cfg = load_config(profile=profile)
    cfg["world"]["retention"] = 200     # ให้มีการลืมใบเก่าทั้งก่อนและหลัง checkpoint

    def play(sim, n):
        out = []
        for i in range(n):
            apps = [sim.honest_application()[0]] if i % 2 else sim.fraud_applications(sim.random_fraud_plan())[0]
            for app in apps:
                out.append((app, [sim.verify(app["application_id"], c, k) for c in CHECK_TYPES for k in (1, 2)],
                            sim.supply_documents(app["application_id"], ["salary_slip", "title_deed"])))
        return out

    a = LoanSim(cfg, 6)
    play(a, 300)
    old_id = next(reversed(a._records))
    text = json.dumps(a.export_state())
    b = LoanSim(cfg, 6)
    b.import_state(json.loads(text))
    assert [b.verify(old_id, c, 3) for c in CHECK_TYPES] == [a.verify(old_id, c, 3) for c in CHECK_TYPES]
    assert json.dumps(play(b, 300)) == json.dumps(play(a, 300))
    assert json.dumps(b.export_state()) == json.dumps(a.export_state())
    with pytest.raises(ValueError):
        LoanSim(cfg, 7).import_state(json.loads(text))
    with pytest.raises(ValueError):
        LoanSim(load_config(profile=None if profile else "v2"), 6).import_state(json.loads(text))


# ---------- โลก v2 ----------

@pytest.fixture(scope="module")
def v2():
    return load_config(profile="v2")


def plan(kind, intensity=1.0):
    return [{"type": kind, "intensity": intensity}]


def fail_rate(sim, kind, check, n=300, tactics=None):
    fails = [sim.verify(sim.fraud_applications(plan(kind), tactics=tactics)[0][0]["application_id"], check)["result"] == "fail"
             for _ in range(n)]
    return sum(fails) / n


def test_v1_refuses_v2_features():
    sim = LoanSim()
    with pytest.raises(ValueError):
        sim.fraud_applications(plan("staged_income"))
    with pytest.raises(ValueError):
        sim.fraud_applications(plan("double_pledge"), tactics={"ask_level": 1})


def test_v2_all_branch_plans_keep_person_and_collateral_consistent(v2):
    sim = LoanSim(v2, 1)
    apps, truths = sim.fraud_applications(plan("loan_stacking"))
    assert len(apps) == 4 and len({a["branch_id"] for a in apps}) == 4 and len({t["case_id"] for t in truths}) == 1
    assert len({json.dumps(a["applicant"]) for a in apps}) == 1
    assert len({a["collateral"]["registration_no"] for a in apps}) == 4
    apps, truths = sim.fraud_applications(plan("double_pledge"))
    assert len({a["collateral"]["registration_no"] for a in apps}) == 1 and len({a["collateral"]["collateral_id"] for a in apps}) == 1
    assert len({t["true_collateral_value"] for t in truths}) == 1
    apps, _ = sim.fraud_applications(plan("loan_stacking") + plan("double_pledge"))
    assert len(apps) == len({a["branch_id"] for a in apps}) == 6


def test_appraiser_collusion_hides_the_gap_but_not_from_second_appraisal(v2):
    sim = LoanSim(v2, 2)
    for _ in range(100):
        a = sim.fraud_applications(plan("appraiser_collusion"))[0][0]["collateral"]["appraisal"]
        assert a["appraised_value"] / a["reference_value"] < 1.5
    assert fail_rate(sim, "appraiser_collusion", "second_appraisal") > 0.8


def test_colluding_employers_confirm_and_concentrate(v2):
    sim = LoanSim(v2, 3)
    assert fail_rate(sim, "employer_collusion", "employer_callback") < 0.08
    assert fail_rate(sim, "occupation_fabrication", "employer_callback") > 0.6
    names = [sim.fraud_applications(plan("employer_collusion"))[0][0]["applicant"]["employer_name"] for _ in range(100)]
    assert len(set(names)) <= 15


def test_staged_income_papers_agree(v2):
    sim = LoanSim(v2, 4)
    codes = [s["code"] for _ in range(200) for s in assess(sim.fraud_applications(plan("staged_income"))[0][0], [], v2)["signals"]]
    assert codes.count("INCOME_DOC_MISMATCH") < 10
    assert 0.15 < fail_rate(sim, "staged_income", "income_crosscheck") < 0.45


def test_tactics(v2):
    sim = LoanSim(v2, 5)
    def mean_ask(level):
        apps = [sim.fraud_applications(plan("nominee_borrower"), tactics={"ask_level": level, "channel": "online"})[0][0] for _ in range(200)]
        assert {a["channel"] for a in apps} == {"online"}
        return sum(a["loan"]["requested_amount"] / a["collateral"]["appraisal"]["appraised_value"] for a in apps) / 200
    assert mean_ask(1.0) > 1.3 * mean_ask(0.0)
    phones = [sim.fraud_applications(plan("nominee_borrower"), tactics={"avoid_ring": True})[0][0]["applicant"]["phone_hash"] for _ in range(100)]
    assert len(set(phones)) == 100
    assert fail_rate(sim, "nominee_borrower", "field_visit", tactics={"avoid_ring": True}) > fail_rate(sim, "nominee_borrower", "field_visit")
    for _ in range(50):
        times = [a["submitted_at"] for a in sim.fraud_applications(plan("double_pledge"), tactics={"pledge_gap_hours": 40})[0]]
        assert times == sorted(times) and times[1][:10] > times[0][:10]
        assert all("08:30" <= t[11:16] <= "16:30" for t in times)
    for bad in ({"ask_level": 2}, {"pledge_gap_hours": 100}, {"channel": "fax"}, {"nope": 1}):
        with pytest.raises(ValueError):
            sim.fraud_applications(plan("double_pledge"), tactics=bad)


def test_v2_honest_people_share_every_trace(v2):
    """คนสุจริตต้องมีลักษณะเดียวกับร่องรอยของกลโกงใหม่บ้าง"""
    data = run_batch(4000, 0.4, BaselineOfficer, v2, seed=8)
    fraud = {g["application_id"]: g["is_fraud"] for g in data["ground_truth"]}
    honest = [a for a in data["applications"] if not fraud[a["application_id"]]]
    def repeats(key):
        seen = {}
        for a in honest:
            seen[key(a)] = seen.get(key(a), 0) + 1
        return max(seen.values()), sum(n > 1 for n in seen.values())
    assert repeats(lambda a: a["applicant"]["employer_name"] or a["application_id"])[0] >= 25
    assert repeats(lambda a: a["applicant"]["national_id"])[1] >= 30
    assert repeats(lambda a: a["collateral"]["registration_no"])[1] >= 10
    assert sum(a["applicant"]["months_in_job"] < 20 for a in honest) >= 200
    crooked = {a["collateral"]["appraisal"]["appraiser_id"] for a, g in zip(data["applications"], data["ground_truth"])
               if "appraiser_collusion" in g["fraud_types"]}
    assert crooked <= {a["collateral"]["appraisal"]["appraiser_id"] for a in honest}


def test_v2_1_removes_generator_artifacts():
    sim = LoanSim(load_config(profile="v2_1"), 1)
    follow_ups = same = 0
    for _ in range(400):
        apps, _ = sim.fraud_applications(plan("loan_stacking"))
        follow_ups += len(apps) - 1
        same += sum(a["branch_id"] == apps[0]["branch_id"] for a in apps[1:])
    assert 0.12 < same / follow_ups < 0.22

    def tamper(sim, make):
        return sum(max(d["scan"]["tamper_score"] for d in make(sim)["documents"]) for _ in range(300)) / 300
    honest = tamper(sim, lambda s: s.honest_application()[0])
    forged = lambda s: s.fraud_applications(plan("document_forgery"))[0][0]
    assert tamper(sim, forged) > honest + 0.15
    assert abs(tamper(LoanSim(load_config(profile="v2"), 1), forged) - honest) < 0.05   # v2 คงเดิมเพื่อเทียบผล


# ---------- เศรษฐกิจ (v3) ----------

def honest_truths(profile, n=1500, seed=1):
    sim = LoanSim(load_config(profile=profile), seed)
    return [sim.honest_application() for _ in range(n)]


def test_economy_indices_match_config():
    now = LoanSim(load_config(profile="v3_normal")).economy()
    assert now == {"phase": "normal", "recession": 0, "income_index": 1.0, "cost_index": 1.0, "fuel_index": 1.0, "aid_per_adult": 0}
    now = LoanSim(load_config(profile="v3_current")).economy()
    assert now["cost_index"] == pytest.approx(0.376 * 1.0358 + 0.09 * 1.29 + 0.534 * 1.0159, abs=1e-4)
    bad = load_config(profile="v3")
    bad["economy"]["fixed_phase"] = "boom"
    with pytest.raises(ValueError):
        LoanSim(bad)
    with pytest.raises(ValueError):
        LoanSim(load_config(profile="v2_1")).economy()


def test_economy_cycles_smoothly():
    cfg = load_config(profile="v3")
    cfg["world"]["mean_minutes_between_applications"] = 240
    sim, seen = LoanSim(cfg, 1), []
    for _ in range(1500):
        sim.honest_application()
        seen.append(sim.economy())
    order = [s["phase"] for i, s in enumerate(seen) if i == 0 or seen[i - 1]["phase"] != s["phase"]]
    assert order[:5] == ["current", "recession", "recovery", "normal", "current"]
    assert max(abs(a["recession"] - b["recession"]) for a, b in zip(seen, seen[1:])) < 0.25


def test_recession_strains_honest_people():
    def stats(profile):
        t = [t for _, t in honest_truths(profile)]
        return (sum(x["true_financial_pressure"] for x in t) / len(t), sum(x["true_monthly_income"] for x in t) / len(t),
                sum(x["true_income_shock"] for x in t) / len(t))
    normal, current, bad = (stats("v3_" + p) for p in ("normal", "current", "recession"))
    assert normal[0] < current[0] < bad[0] and normal[1] > bad[1] and normal[2] < bad[2]


def test_hardship_alone_does_not_reveal_fraud():
    cfg = load_config(profile="v3_recession")
    data = run_batch(2500, 0.4, BaselineOfficer, cfg, seed=5)
    truth = {g["application_id"]: g for g in data["ground_truth"]}
    first = {g["case_id"]: g["application_id"] for g in reversed(data["ground_truth"])}
    apps = [a for a in data["applications"] if a["application_id"] in set(first.values())]
    def auc(get):
        x = [get(a) for a in apps if truth[a["application_id"]]["is_fraud"]]
        y = [get(a) for a in apps if not truth[a["application_id"]]["is_fraud"]]
        return sum((i > j) + 0.5 * (i == j) for i in x for j in y) / len(x) / len(y)
    assert abs(auc(lambda a: truth[a["application_id"]]["true_financial_pressure"]) - 0.5) < 0.06
    assert abs(auc(lambda a: a["applicant"]["household_size"]) - 0.5) < 0.05
    assert abs(auc(lambda a: a["applicant"]["declared_monthly_expenses"]) - 0.5) < 0.05


def test_same_person_keeps_same_household():
    sim = LoanSim(load_config(profile="v3"), 3)
    apps, truths = sim.fraud_applications(plan("loan_stacking"))
    assert len({(t["true_financial_pressure"], t["true_monthly_expenses"]) for t in truths}) == 1
    assert len({json.dumps(a["applicant"]) for a in apps}) == 1


# ---------- การผ่อนชำระ (v3) ----------

def test_strategic_default_pays_then_stops():
    sim = LoanSim(load_config(profile="v3_normal"), 1)
    for intensity, months in ((1.0, 1), (0.0, 6)):
        for _ in range(60):
            app = sim.fraud_applications(plan("strategic_default", intensity))[0][0]
            perf, hidden = sim.repay(app["application_id"])
            if hidden["default_type"] == "strategic":
                assert perf["defaulted"] and perf["statuses"].endswith("MMM") and len(perf["statuses"]) <= months + 3
                if "M" not in perf["statuses"][:months]:
                    assert perf["statuses"] == "P" * months + "MMM"
            assert sim.repay(app["application_id"]) == (perf, hidden)


def test_repayment_money_adds_up():
    sim = LoanSim(load_config(profile="v3"), 2)
    for i in range(300):
        app = sim.honest_application()[0] if i % 2 else sim.fraud_applications(sim.random_fraud_plan())[0][0]
        perf, hidden = sim.repay(app["application_id"])
        loan = app["loan"]
        balance, collected = loan["requested_amount"], 0
        for s in perf["statuses"]:
            balance *= 1 + loan["annual_rate"] / 12
            if s == "P":
                balance, collected = max(0, balance - loan["monthly_installment"]), collected + loan["monthly_installment"]
        assert abs(balance - perf["outstanding_thb"]) <= 1
        assert 0 <= perf["recovered_thb"] <= perf["outstanding_thb"] and hidden["credit_loss_thb"] >= 0
        end = perf["recovered_thb"] if perf["defaulted"] else balance
        assert abs(hidden["profit_thb"] - (collected + end - loan["requested_amount"] + loan["upfront_fees"])) <= 2
        assert perf["defaulted"] == perf["statuses"].endswith("MMM") == (hidden["default_type"] is not None)


def test_recession_raises_honest_defaults():
    def rate(profile):
        sim = LoanSim(load_config(profile=profile), 3)
        hits = [sim.repay(sim.honest_application()[0]["application_id"])[1]["default_type"] for _ in range(1500)]
        assert set(hits) <= {None, "hardship"}
        return sum(h is not None for h in hits) / len(hits)
    assert rate("v3_recession") > 1.3 * rate("v3_normal") > 0


def test_repayments_only_for_approved():
    data = run_batch(300, 0.4, BaselineOfficer, load_config(profile="v3"), seed=4)
    approved = {d["application_id"] for d in data["decisions"] if d["outcome"] == "approve"}
    assert {r["application_id"] for r in data["repayments"]} == approved
    with pytest.raises(ValueError):
        sim = LoanSim()
        sim.repay(sim.honest_application()[0]["application_id"])


# ---------- รายละเอียดการปลอม ----------

def describe(sim, manipulations, checks=()):
    app, truth = (x[0] for x in sim.fraud_applications(manipulations))
    return describe_falsification(app, truth, [sim.verify(app["application_id"], c) for c in checks], sim.cfg)


def test_every_fraud_application_is_explained():
    """ทุกใบทุจริตต้องบอกได้ว่าอะไรเท็จ และทุกกลโกงต้องมีรายการของตัวเอง"""
    from loansim.falsification import GAPS, ITEMS, METHODS
    for profile in ("v2_1", "v3", "v5", "v6"):
        cfg, seen = load_config(profile=profile), set()
        sim = LoanSim(cfg, 1)
        for kind in fraud_types(cfg):
            for intensity in (0.3, 1.0):
                for _ in range(20):
                    items = describe(sim, plan(kind, intensity), ["registry_lookup", "credit_bureau"])
                    assert items or kind == "document_forgery", kind
                    for it in items:
                        assert it["item"] in ITEMS and it["method"] in METHODS and it["gap"] in GAPS
                    seen |= {it["fraud_type"] for it in items}
        assert seen == set(fraud_types(cfg))   # document_forgery เดี่ยวต้องมีรายละเอียดบางใบ
        app, truth = sim.honest_application()
        assert describe_falsification(app, truth, [], cfg) == []


def test_documents_named_match_what_the_simulator_changed():
    sim = LoanSim(load_config(profile="v3"), 2)
    both = [{"type": "income_inflation", "intensity": 0.8}, {"type": "document_forgery", "intensity": 1.0}]
    for _ in range(60):   # intensity 1 = แก้ทุกฉบับ
        app, truth = (x[0] for x in sim.fraud_applications(both))
        items = describe_falsification(app, truth, [], sim.cfg)
        have = {d["doc_type"] for d in app["documents"]} & {"salary_slip", "bank_statement", "income_certificate"}
        if have:
            assert {i["item"] for i in items} == have and {i["method"] for i in items} == {"figures_altered"}
    for _ in range(60):   # ไม่ปลอมเอกสาร = มีแต่คำแจ้งเท็จ
        items = describe(sim, plan("income_inflation", 0.8))
        assert [i["item"] for i in items] == ["income_statement"] and items[0]["declared"] > items[0]["actual"]


def test_detection_states():
    sim = LoanSim(load_config(profile="v3"), 3)
    states = {describe(sim, plan("appraiser_collusion"), ["second_appraisal"])[0]["detection"]["second_appraisal"] for _ in range(200)}
    assert states == {"caught", "missed", "inconclusive"}
    item = describe(sim, plan("appraiser_collusion"))[0]
    assert item["detection"] == {"second_appraisal": "not_run"} and item["gap"] == "not_checked"
    assert describe(sim, plan("strategic_default"))[0]["gap"] == "no_direct_check"


@pytest.mark.parametrize("other", [None, *(t for t in FRAUD_TYPES + FRAUD_TYPES_V2 + FRAUD_TYPES_V3 if t != "document_forgery")])
def test_v4_forgery_always_names_a_document_and_leaves_a_trace(other):
    sim = LoanSim(load_config(profile="v4"), 7)
    manipulations = plan("document_forgery", 0.3) + (plan(other, 0.6) if other else [])
    tamper = []
    for _ in range(60):
        apps, truths = sim.fraud_applications(manipulations)
        for app, truth in zip(apps, truths):
            docs = {d["document_id"]: d for d in app["documents"]}
            changed = truth["true_altered_documents"]
            assert changed or other == "identity_misuse"
            assert all(docs[c["document_id"]]["doc_type"] == c["doc_type"] for c in changed)
            tamper += [docs[c["document_id"]]["scan"]["tamper_score"] for c in changed]
            named = {(i["item"], i["method"]) for i in describe_falsification(app, truth, [], sim.cfg)}
            for c in changed:
                assert (c["doc_type"], c["method"]) in named
            assert any(i["is_document"] for i in describe_falsification(app, truth, [], sim.cfg))
    if tamper:
        assert sum(tamper) / len(tamper) > 0.17 + 0.12


# ---------- v5: ขบวนการจัดหารถมาหลอกจำนำ ----------

VEHICLES = COLLATERAL_TYPES[:5]


def ring_apps(sim, n, intensity=0.6, extra=(), **kw):
    out = []
    for _ in range(n):
        apps, truths = sim.fraud_applications(plan("vehicle_ring", intensity) + list(extra), **kw)
        out += zip(apps, truths)
    return out


def test_ring_is_v5_vehicles_only():
    old = LoanSim(load_config(profile="v4"))
    with pytest.raises(ValueError):
        old.fraud_applications(plan("vehicle_ring"))
    with pytest.raises(ValueError):
        old.verify(old.honest_application()[0]["application_id"], "previous_owner_check")
    sim = LoanSim(load_config(profile="v5"))
    with pytest.raises(ValueError):
        sim.fraud_applications(plan("vehicle_ring"), collateral_type="land")
    for app, truth in ring_apps(sim, 200):
        assert app["collateral"]["type"] in VEHICLES and truth["true_owner"] is False and truth["true_ring_id"]


def test_ring_traces_overlap_with_honest_people():
    """ทุกร่องรอยต้องพบในคนสุจริตด้วย และพบในขบวนการบ่อยกว่า แต่ไม่ครบทุกใบ"""
    sim = LoanSim(load_config(profile="v5"), 4)
    honest = [sim.honest_application() for _ in range(3000)]
    honest = [x for x in honest if x[0]["collateral"]["type"] in VEHICLES]
    codes = ("RECENT_TRANSFER", "TRANSFER_PENDING", "HOLDING_MISMATCH", "VEHICLE_USE_MISMATCH", "SHARED_CONTACT",
             "DUPLICATE_COLLATERAL", "PREVIOUS_OWNER_DISPUTES")

    def rates(cases):
        seen = dict.fromkeys(codes, 0)
        for app, _ in cases:
            checks = [sim.verify(app["application_id"], c, 3) for c in
                      ("registry_lookup", "internal_duplicate_search", "field_visit", "previous_owner_check")]
            a = assess(app, checks, sim.cfg)
            for code in {r["code"] for r in a["signals"] + a["adverse"]} & set(codes):
                seen[code] += 1
        return {c: n / len(cases) for c, n in seen.items()}
    good, bad = rates(honest), rates(ring_apps(sim, 800))
    for c in codes:
        assert 0.005 < good[c] < bad[c] < 0.75, (c, good[c], bad[c])


def test_better_prepared_ring_reuses_more_and_shows_less():
    sim = LoanSim(load_config(profile="v5"), 5)
    def stats(intensity, **kw):
        cases = ring_apps(sim, 700, intensity, **kw)
        dispute = sum(sim.verify(a["application_id"], "previous_owner_check")["findings"].get("sale_confirmed") is False for a, _ in cases)
        phones, cars = {a["applicant"]["phone_hash"] for a, _ in cases}, {a["collateral"]["registration_no"] for a, _ in cases}
        return dispute, len(cases) - len(phones), len(cases) - len(cars)
    low, high, alone = stats(0.1), stats(1.0), stats(1.0, tactics={"avoid_ring": True})
    assert high[0] < low[0] and high[1] > low[1] and high[2] > low[2]
    assert alone[1:] == (0, 0)


def test_rings_are_replaced_and_their_referrers_have_honest_customers():
    sim = LoanSim(load_config(profile="v5"), 6)
    honest = {sim.honest_application()[0]["referral"]["referrer_id"] for _ in range(3000)}
    cases = ring_apps(sim, 600, 1.0)
    rings = [t["true_ring_id"] for _, t in cases]
    assert len(set(rings)) > 10 and max(rings.count(r) for r in set(rings)) <= 40
    assert {a["referral"]["referrer_id"] for a, _ in cases} <= honest | {None}


def test_pending_transfer_is_unknown_not_mismatch():
    sim = LoanSim(load_config(profile="v5"), 7)
    states = set()
    for app, truth in [sim.honest_application() for _ in range(2500)] + ring_apps(sim, 200):
        v = sim.verify(app["application_id"], "registry_lookup")
        if v["result"] == "inconclusive":
            continue
        pending = truth["true_transfer_status"] == "pending"
        assert (v["findings"]["owner_matches"] is None) == pending == (v["findings"]["last_transfer_days"] is None)
        assert "OWNER_MISMATCH" not in {r["code"] for r in assess(app, [v], sim.cfg)["adverse"]} or not pending
        states.add((truth["is_fraud"], truth["true_transfer_status"]))
    assert {(False, "pending"), (False, "registered"), (True, "pending"), (True, "registered"), (True, "none")} == states


def test_ring_loans_are_mostly_lost():
    sim = LoanSim(load_config(profile="v5"), 8)
    results = [sim.repay(a["application_id"])[0] for a, _ in ring_apps(sim, 500)]
    lost = [r for r in results if r["defaulted"]]
    assert len(lost) > 0.75 * len(results)
    assert {r["collateral_outcome"] for r in lost} == {"sold", "missing", "claimed"}
    assert sum(r["recovered_thb"] == 0 for r in lost) > 0.8 * len(lost)
    assert all(r["collateral_outcome"] is None for r in results if not r["defaulted"])


def test_ring_plans_combine_with_every_other_type():
    cfg = load_config(profile="v5")
    sim = LoanSim(cfg, 9)
    for other in fraud_types(cfg):
        if other == "vehicle_ring":
            continue
        for app, truth in ring_apps(sim, 25, 0.5, plan(other, 0.7)):
            assert app["collateral"]["type"] in VEHICLES or other == "loan_stacking"
            items = describe_falsification(app, truth, [], cfg)
            assert {"vehicle_ring"} <= {i["fraud_type"] for i in items}
            for c in truth.get("true_altered_documents", ()):
                assert (c["doc_type"], c["method"]) in {(i["item"], i["method"]) for i in items}
            sim.repay(app["application_id"])


# ---------- v6: ข้อเสนอวงเงินอื่น และการยืนยันเอกสารรายได้ ----------

def v6(seed):
    return LoanSim(load_config(profile="v6"), seed)


def test_offers_need_v6():
    sim = LoanSim(load_config(profile="v5"))
    app, _ = sim.honest_application()
    loan, i = loan_terms(app, app["loan"]["requested_amount"]), app["application_id"]
    for call in (lambda: sim.repay(i, loan), lambda: sim.respond_to_offer(i, loan), lambda: sim.verify(i, "income_issuer_check")):
        with pytest.raises(ValueError):
            call()


def test_loan_terms():
    app, _ = v6(1).honest_application()
    ask = app["loan"]["requested_amount"]
    assert loan_terms(app, ask) == app["loan"]
    half, split = loan_terms(app, ask // 2), loan_terms(app, ask, ask // 2, 3)
    assert (half["term_months"], half["annual_rate"]) == (app["loan"]["term_months"], app["loan"]["annual_rate"])
    assert half["monthly_installment"] == pytest.approx(app["loan"]["monthly_installment"] / 2, abs=2)
    d, rate, balance = split["disbursement"], split["annual_rate"] / 12, ask // 2
    for m in range(split["term_months"]):   # ผ่อนครบตามตารางแล้วหนี้ต้องหมด
        balance = balance * (1 + rate) - (d["first_installment"] if m < 3 else d["second_installment"])
        balance += d["second_amount"] if m == 2 else 0
    assert abs(balance) < 200
    for bad in ((ask + 1000,), (0,), (ask, ask, 3), (ask, ask // 2), (ask, ask // 2, 0)):
        with pytest.raises(ValueError):
            loan_terms(app, *bad)


def test_smaller_loan_never_makes_the_same_borrower_worse():
    sim = v6(2)
    better = 0
    for k in range(1200):
        app, truth = sim.honest_application() if k % 3 else [x[0] for x in sim.fraud_applications(plan("strategic_default", 0.5))]
        i, ask = app["application_id"], app["loan"]["requested_amount"]
        full, small = sim.repay(i), sim.repay(i, loan_terms(app, ask * 0.6))
        assert sim.repay(i, loan_terms(app, ask)) == full == sim.repay(i)
        assert small[0]["months_paid"] >= full[0]["months_paid"] or not full[0]["defaulted"]
        assert not (small[0]["defaulted"] and not full[0]["defaulted"])
        better += full[0]["defaulted"] and not small[0]["defaulted"]
        if truth["is_fraud"]:   # เจตนาไม่เปลี่ยนตามวงเงิน
            assert small[0]["defaulted"] and small[0]["months_paid"] <= 3   # intensity 0.5 = ตั้งใจจ่าย 3 งวด
    assert better > 10


def test_second_part_only_after_on_time_payments():
    sim = v6(3)
    seen = set()
    for k in range(900):
        app, _ = sim.honest_application() if k % 2 else [x[0] for x in sim.fraud_applications(plan("strategic_default", 1.0))]
        ask = app["loan"]["requested_amount"]
        p, h = sim.repay(app["application_id"], loan_terms(app, ask, ask / 2, 3))
        on_time = p["statuses"].startswith("PPP")
        assert p["second_part_released"] is on_time and p["disbursed_thb"] == (ask if on_time else ask / 2)
        if p["defaulted"]:
            assert h["kept_thb"] <= p["disbursed_thb"]
        seen.add((k % 2, on_time))
    assert len(seen) == 4
    assert sim.repay(app["application_id"])[0]["second_part_released"] is None


def test_offer_answers_are_fixed_and_monotonic():
    sim = v6(4)
    rate = {}
    for kind in ("honest", "fraud"):
        yes = dict.fromkeys((1.0, 0.8, 0.6, 0.4), 0)
        for _ in range(600):
            app, _ = sim.honest_application() if kind == "honest" else [x[0] for x in sim.fraud_applications(plan("income_inflation"))]
            i, ask = app["application_id"], app["loan"]["requested_amount"]
            answers = [sim.respond_to_offer(i, loan_terms(app, ask * s)) for s in yes]
            assert answers == [sim.respond_to_offer(i, loan_terms(app, ask * s)) for s in yes] == sorted(answers)
            for s, a in zip(yes, answers):
                yes[s] += a == "accept"
        rate[kind] = yes
        assert yes[1.0] == 600 > yes[0.8] > yes[0.6] > yes[0.4] > 0
    assert abs(rate["honest"][0.6] - rate["fraud"][0.6]) < 0.35 * 600   # คำตอบไม่ใช่เฉลย


def test_issuer_check_finds_false_papers_but_not_collusion():
    sim = v6(5)
    def fails(manipulations):
        n = hit = 0
        for _ in range(500):
            app, _ = sim.honest_application() if not manipulations else [x[0] for x in sim.fraud_applications(manipulations)]
            v = sim.verify(app["application_id"], "income_issuer_check")
            if v["result"] != "inconclusive":
                n += 1
                hit += v["findings"]["document_confirmed"] is False
        return hit / n
    forged = plan("income_inflation", 0.8) + plan("document_forgery", 1.0)
    assert fails(forged) > 0.75
    for quiet in ([], plan("employer_collusion"), plan("staged_income"), plan("income_inflation")):
        assert fails(quiet) < 0.06
