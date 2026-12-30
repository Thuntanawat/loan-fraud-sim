import copy
import csv
import json
import sqlite3

import pytest

from loankb import ConflictError, KnowledgeDB, LeakageError
from loankb.__main__ import main
from loankb.db import DEFAULT_KEEP
from loankb.dictionary import FLAT, TABLES, build
from loankb.export import export_falsifications, flat_rows, monthly_irr
from loankb.sample import sample_cases

CASES = sample_cases(400, seed=1)


@pytest.fixture
def db(tmp_path):
    with KnowledgeDB(tmp_path / "k.db") as d:
        d.start_run("r", is_sample=False)
        yield d


def count(db, table):
    return db.query(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]


def test_batch_is_repeatable_and_complete(db):
    assert db.record_batch("r", "b1", CASES) == 400
    before = {t: count(db, t) for t in TABLES}
    assert db.record_batch("r", "b1", CASES) == 0
    for c in CASES[:20]:
        assert db.record_round("r", **c) is False
    assert {t: count(db, t) for t in TABLES} == before
    assert count(db, "v_round") == 400
    kinds = {r["kind"] for r in db.query("SELECT kind FROM kn_pattern")}
    assert kinds == {"attack", "defence"}


def test_conflict_rolls_back_whole_batch(db):
    db.record_batch("r", "b1", CASES[:5])
    changed = copy.deepcopy(CASES[4])
    changed["application"]["applicant"]["age"] += 1
    with pytest.raises(ConflictError):
        db.record_batch("r", "b2", [CASES[10], changed])
    assert count(db, "obs_application") == 5 and count(db, "kn_batch") == 1


def test_truth_in_officer_record_is_refused(db):
    for part, path in (("application", lambda c: c["application"]["applicant"]),
                       ("verification", lambda c: c["verifications"][0]["findings"]),
                       ("decision", lambda c: c["decisions"][0]["metrics"])):
        case = copy.deepcopy(CASES[0])
        path(case)["true_monthly_income"] = 1
        with pytest.raises(LeakageError, match=part):
            db.record_round("r", **case)
    assert count(db, "obs_application") == 0


def test_officer_connection_cannot_read_truth(db):
    db.record_batch("r", "b1", CASES[:30])
    officer = KnowledgeDB.open_officer(db.path)
    assert officer.query("SELECT COUNT(*) AS n FROM obs_application")[0]["n"] == 30
    officer.query("SELECT * FROM v_signal")
    for name in [t for t in TABLES if t.startswith(("truth_", "kn_", "post_"))] + ["v_round", "kn_credit_result", "kn_falsification", "v_falsification", "kn_ring", "kn_pattern", "kn_fraud_type_rate"]:
        with pytest.raises(sqlite3.DatabaseError):
            officer.query(f"SELECT * FROM {name}")
    with pytest.raises(sqlite3.DatabaseError):
        officer.con.execute("DELETE FROM obs_document")


def test_sampling_keeps_frauds_that_won_and_weights_are_unbiased(db):
    cases = sample_cases(6000, seed=3)
    db.record_batch("r", "b1", cases, keep=DEFAULT_KEEP)
    rows = db.query("SELECT result, SUM(n) AS n, SUM(n_kept) AS kept FROM kn_rollup GROUP BY 1")
    full = {r["result"]: r["n"] for r in rows}
    kept = {r["result"]: r["kept"] for r in rows}
    assert sum(full.values()) == 6000 and kept["fraud_approved"] == full["fraud_approved"]
    weighted = {r["result"]: r["w"] for r in db.query("SELECT result, SUM(sample_weight) AS w FROM v_round GROUP BY 1")}
    for result, n in full.items():
        assert weighted[result] == pytest.approx(n, rel=0.25)


def test_flat_rows_match_dictionary_and_carry_no_later_facts(db):
    case = copy.deepcopy(next(c for c in CASES if c["decisions"][0]["outcome"] == "approve"))
    late = dict(case["verifications"][0], verification_id="VER-late", result="fail",
                completed_at="2030-01-01T00:00:00+07:00", findings={"monthly_debt": 999999})
    case["verifications"].append(late)
    db.record_round("r", **case)
    row = next(flat_rows(db))
    assert list(row) == list(FLAT)
    assert row["x_ver_bureau_debt"] != 999999
    assert db.query("SELECT * FROM v_signal WHERE signal = 'CHECK_FAIL:credit_bureau'") == []


def test_features_do_not_depend_on_truth(db):
    case = copy.deepcopy(CASES[0])
    db.record_round("r", **case)
    db.start_run("flipped", is_sample=False)
    case["truth"] = {"application_id": case["truth"]["application_id"], "is_fraud": not case["truth"]["is_fraud"],
                     "fraud_types": [] if case["truth"]["is_fraud"] else ["identity_misuse"]}
    db.record_round("flipped", **case)
    a, b = ({k: v for k, v in r.items() if k.startswith("x_")} for r in flat_rows(db))
    assert a == b


def test_every_db_column_is_documented(db):
    tables = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    assert tables == set(TABLES)
    build()  # raises KeyError on an undocumented column
    for name, (_, columns) in TABLES.items():
        assert set(columns) <= {r["name"] for r in db.query(f"PRAGMA table_info({name})")}


def test_import_live_jsonl(db, tmp_path):
    run = tmp_path / "run-x"
    (run / "officer").mkdir(parents=True)
    (run / "truth").mkdir()
    lines = lambda recs: "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
    some = CASES[:10]
    (run / "officer/applications.jsonl").write_text(lines(c["application"] for c in some), encoding="utf-8")
    (run / "officer/verifications.jsonl").write_text(lines(v for c in some for v in c["verifications"]), encoding="utf-8")
    (run / "officer/decisions.jsonl").write_text(lines(d for c in some for d in c["decisions"]), encoding="utf-8")
    (run / "truth/ground_truth.jsonl").write_text(lines(c["truth"] for c in some), encoding="utf-8")
    ids = [{"application_id": c["application"]["application_id"]} for c in some]
    out = run / "truth/outcomes.jsonl"
    out.write_text(lines(ids[:6]) + '{"application_id": "AP', encoding="utf-8")
    assert db.import_run(run, False)["new_finished_rounds"] == 6
    out.write_text(lines(ids), encoding="utf-8")
    (run / "run.json").write_text("{}")
    assert db.import_run(run, False) == {"run_id": "run-x", "applications": 10, "new_finished_rounds": 4,
                                         "unfinished": 0, "records_without_application": 0}
    assert db.import_run(run, False)["new_finished_rounds"] == 0


def test_irr_reference_value():
    # 100,000 over 12 months at 1% a month has an installment of 8,884.88
    assert monthly_irr(100_000, 8_884.88, 12) == pytest.approx(0.01, abs=1e-6)
    assert monthly_irr(100_000, 1, 12) is None


def test_cli_sample_export_snapshot(tmp_path, capsys):
    db, out, snap = (str(tmp_path / n) for n in ("a.db", "a.csv", "b.db"))
    main(["sample", db, "-n", "50"])
    assert main(["export", db, out]) == 1  # sample data never slips into a real export
    assert main(["export", db, out, "--data", "sample", "--stage", "application"]) == 0
    with open(out, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 50 and not any(k.startswith("x_ver_") for k in rows[0])
    main(["snapshot", db, snap])
    main(["stats", snap])
    assert "attack" in capsys.readouterr().out


def test_documents_added_only_reach_later_stage_features(db):
    case = copy.deepcopy(CASES[0])
    app_id = case["application"]["application_id"]
    doc = dict(case["application"]["documents"][0], document_id="DOC-late", scan={"tamper_score": 0.99, "legibility": 0.1})
    case["documents_added"] = [{"application_id": app_id, "round": 1, "documents": [doc]}]
    case["outcome"] = {"application_id": app_id, "eligible_on_truth": False, "new_field": 5}
    db.record_round("r", **case)
    row = next(flat_rows(db))
    assert row["x_app_max_tamper_score"] < 0.99 and row["x_app_n_documents"] == 3
    assert row["x_ver_max_tamper_score"] == 0.99 and row["x_ver_n_documents_added"] == 1
    assert row["y_eligible_on_truth"] == 0
    assert db.query("SELECT extra_json FROM truth_outcome")[0]["extra_json"] == '{"new_field":5}'


def test_older_file_is_upgraded_in_place(tmp_path):
    path = tmp_path / "old.db"
    with KnowledgeDB(path) as d:
        d.start_run("r", is_sample=False)
        d.record_batch("r", "b", CASES[:5])
        for view in d.query("SELECT name FROM sqlite_master WHERE type = 'view'"):
            d.con.execute(f"DROP VIEW {view['name']}")
        d.con.execute("ALTER TABLE truth_outcome DROP COLUMN eligible_on_truth")
        d.con.execute("ALTER TABLE obs_document DROP COLUMN received_round")
        d.con.execute("PRAGMA user_version = 0")
    with KnowledgeDB(path) as d:
        assert count(d, "v_round") == 5 and len(list(flat_rows(d))) == 5
        assert d.record_round("r", **CASES[0]) is False


def test_tactics_are_hidden_truth(db):
    case = copy.deepcopy(next(c for c in CASES if c["truth"]["is_fraud"]))
    case["truth"]["tactics"] = {"channel": "online", "ask_level": 0.7}
    db.record_round("r", **case)
    assert json.loads(next(flat_rows(db))["y_tactics"])["channel"] == "online"
    # a 0.2 file kept tactics in extra_json; after the upgrade the same record is still recognised
    db.con.execute("UPDATE truth_label SET extra_json = json_object('tactics', json(tactics)), tactics = NULL")
    db.con.execute("PRAGMA user_version = 2")
    with KnowledgeDB(db.path) as upgraded:
        assert upgraded.record_round("r", **case) is False
        assert upgraded.query("SELECT extra_json FROM truth_label") == [{"extra_json": None}]
    case["application"]["tactics"] = {}
    with pytest.raises(LeakageError):
        db.record_round("r", **case)


def v3_case(defaulted=True):
    case = copy.deepcopy(next(c for c in CASES if c["decisions"][0]["outcome"] == "approve" and not c["truth"]["is_fraud"]))
    app_id = case["application"]["application_id"]
    case["application"]["applicant"].update(household_size=4, declared_monthly_expenses=9000, months_at_address=30)
    case["application"]["economy"] = {"phase": "recession", "recession": 0.8, "income_index": 0.95,
                                      "cost_index": 1.1, "fuel_index": 1.2, "aid_per_adult": 0}
    case["truth"].update(true_monthly_expenses=9500, true_income_shock=True, true_financial_pressure=0.6)
    case["outcome"] = {"application_id": app_id, "would_default": defaulted, "defaulted": defaulted,
                       "default_type": "hardship" if defaulted else None, "credit_loss_thb": 500 * defaulted,
                       "kept_thb": 0, "profit_thb": -500}
    case["repayment"] = {"application_id": app_id, "statuses": "PMMM", "months_paid": 1, "defaulted": defaulted,
                         "default_month": 4, "outstanding_thb": 1, "recovered_thb": 0,
                         "known_at": "2027-06-01T00:00:00+07:00"}
    return case


def test_repayment_and_economy(db):
    case = v3_case()
    app_id = case["application"]["application_id"]
    # a loan that went bad is kept although this result is otherwise dropped
    assert db.record_batch("r", "b", [case], keep={"defaulted": 1.0, "good_approved": 0.0}) == 1
    assert db.record_round("r", **case) is False
    row = next(flat_rows(db))
    assert (row["x_app_economy_phase"], row["y_would_default"], row["y_months_paid"]) == ("recession", 1, 1)
    assert db.repayments_known("r", "2027-05-31T00:00:00+07:00") == []
    assert [r["application_id"] for r in db.repayments_known("r", "2027-06-02T00:00:00+07:00")] == [app_id]
    assert db.query("SELECT n_defaulted, credit_loss_thb FROM kn_rollup") == [{"n_defaulted": 1, "credit_loss_thb": 500}]
    assert db.query("SELECT default_rate FROM kn_credit_result") == [{"default_rate": 1.0}]
    case["decisions"][0]["metrics"]["would_default"] = True
    with pytest.raises(LeakageError):
        db.record_round("r", **case)


def test_falsifications(db, tmp_path):
    case = copy.deepcopy(next(c for c in CASES if c["truth"]["is_fraud"] and c["decisions"][0]["outcome"] == "approve"))
    app_id = case["application"]["application_id"]
    item = {"item": "salary_slip", "is_document": True, "method": "figures_altered", "fraud_type": "document_forgery",
            "declared": 28000, "actual": 16000, "certain": True, "detection": {"income_crosscheck": "not_run"},
            "signals": {"DOC_TAMPER_SUSPECTED": False}, "gap": "not_checked", "summary_th": "สลิปเงินเดือน"}
    case["falsifications"] = {"application_id": app_id, "items": [item]}
    db.record_round("r", **case)
    assert db.record_round("r", **case) is False
    row = next(flat_rows(db))
    assert (row["y_n_false_documents"], row["y_false_items"]) == (1, "salary_slip:figures_altered")
    known = db.query("SELECT n, n_approved, passed_not_checked FROM kn_falsification")
    assert known == [{"n": 1, "n_approved": 1, "passed_not_checked": 1}]
    assert export_falsifications(db, tmp_path / "f.csv", passed_only=True) == 1
    honest = next(c for c in CASES if not c["truth"]["is_fraud"])
    db.record_round("r", **honest)
    with pytest.raises(ValueError):
        db.add_falsifications("r", {"application_id": honest["application"]["application_id"], "items": [item]})


def test_stored_case_can_be_rebuilt_and_described(db):
    db.record_batch("r", "b", CASES)
    for case in CASES[:50]:
        back = db.load_case("r", case["application"]["application_id"])
        expected = {**case["application"], "documents": back["application"]["documents"], "schema_version": "0.1"}
        assert {**back["application"], "schema_version": "0.1"} == expected
        assert back["application"]["documents"] == case["application"]["documents"]
        assert back["verifications"] == case["verifications"]
        assert back["truth"]["fraud_types"] == case["truth"]["fraud_types"]
    frauds = sum(c["truth"]["is_fraud"] for c in CASES)
    assert db.describe_missing("r", lambda case: []) == frauds
    assert db.describe_missing("r", lambda case: []) == 0


def test_vehicle_ring_and_pending_transfer(db):
    case = v3_case()
    app, app_id = case["application"], case["application"]["application_id"]
    app["referral"] = {"type": "dealer", "referrer_id": "REF-1"}
    app["collateral"]["holding"] = {"months_held": 24, "acquired_from": "private"}
    case["truth"].update(is_fraud=True, fraud_types=["vehicle_ring"], manipulations=[],
                         true_ring_id="RING-1", true_transfer_status="pending")
    case["repayment"]["collateral_outcome"] = "missing"
    case["verifications"] = [{
        "verification_id": "VER-1", "application_id": app_id, "check_type": "registry_lookup", "round": 1,
        "completed_at": case["decisions"][0]["decided_at"], "result": "pass", "cost_thb": 1,
        "findings": {"owner_matches": None, "last_transfer_days": 61, "lien_found": False}}]
    db.record_round("r", **case)
    row = next(flat_rows(db))
    assert (row["x_ver_owner_matches"], row["x_ver_declared_holding_minus_registry_months"]) == ("pending", 22.0)
    assert not any("ring" in k.split("_") or "transfer_status" in k for k in row if k.startswith("x_"))
    ring = db.query("SELECT * FROM kn_ring")[0]
    assert (ring["n_approved"], ring["n_vehicle_lost"], ring["n_referrers"]) == (1, 1, 1)
    # a file from before 0.6 held these among the unknown fields
    db.con.execute("UPDATE obs_application SET extra_json = json_set(extra_json, '$.referral', json(?), "
                   "'$.\"collateral.holding\"', json(?)), "
                   "referral_type = NULL, referrer_id = NULL, months_held = NULL, acquired_from = NULL",
                   (json.dumps(app["referral"]), json.dumps(app["collateral"]["holding"])))
    db.con.execute("UPDATE post_repayment SET extra_json = '{\"collateral_outcome\":\"missing\"}', collateral_outcome = NULL")
    db.con.execute("PRAGMA user_version = 5")
    with KnowledgeDB(db.path) as upgraded:
        assert upgraded.record_round("r", **case) is False


def test_smaller_split_offer(db):
    case = v3_case(defaulted=False)
    asked = case["application"]["loan"]["requested_amount"]
    final = case["decisions"][0]
    final["approved_amount"] = asked // 2
    final["approved_terms"] = {"requested_amount": asked // 2, "disbursement": {"first_amount": 1000}}
    case["repayment"].update(disbursed_thb=1000, second_part_released=False)
    db.record_round("r", **case)
    assert db.record_round("r", **case) is False
    row = next(flat_rows(db))
    assert row["d_approved_to_requested"] == pytest.approx(0.5, abs=0.01)
    assert (row["d_split_payment"], row["y_disbursed_thb"], row["y_second_part_released"]) == (1, 1000, 0)
    assert db.query("SELECT n_approved FROM kn_credit_result") == [{"n_approved": 1}]
    db.con.execute("UPDATE truth_outcome SET offer_accepted = 0")
    assert db.query("SELECT n_approved FROM kn_credit_result") == []
