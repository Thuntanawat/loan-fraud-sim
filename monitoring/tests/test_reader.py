import sqlite3
"""python3 -m unittest discover tests"""
import json, sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from reader import FILES, false_documents, DbReader, RunReader, read_compare, read_exams, read_history, read_points, to_round

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
KB = ROOT.parent / "knowledge"
sys.path.insert(0, str(KB))


def case(i, result="fraud_blocked", late=False):
    a = {"application_id": f"A{i}", "submitted_at": "2027-01-04T09:00:00+07:00", "branch_id": "B1",
         "applicant": {"occupation": "driver", "months_in_job": 3},
         "collateral": {"type": "car", "appraisal": {"appraised_value": 120, "reference_value": 100}},
         "documents": [{"document_id": f"DOC{i}", "doc_type": "salary_slip", "scan": {"tamper_score": .7}}]}
    v = [{"verification_id": f"V{i}{n}", "application_id": f"A{i}", "check_type": c, "result": r,
          "completed_at": "2027-01-04T12:00:00+07:00" if late and c == "field_visit" else "2027-01-04T10:00:00+07:00"}
         for n, (c, r) in enumerate([("field_visit", "fail"), ("credit_bureau", "pass"), ("identity_check", "inconclusive")])]
    d = {"decision_id": f"D{i}", "application_id": f"A{i}", "round": 1, "decided_at": "2027-01-04T11:00:00+07:00",
         "decided_by": "x", "outcome": "reject", "is_final": True, "approved_amount": 90000,
         "reasons": [{"code": "OFFICER_RULE", "effect": "reject", "config_key": "R-0001"}, {"code": "LTV_OVER_LIMIT", "effect": "reject", "config_key": "x"}], "metrics": {"ltv": .8, "dsr": .3, "irr": .2}}
    o = {"application_id": f"A{i}", "case_id": "C", "is_fraud": True, "fraud_types": ["double_pledge"], "result": result,
         "winner": "officer", "decisive_codes": ["X"], "loss_exposure_thb": 0}
    return a, v, d, o


def write(root, c, tail="\n"):
    a, v, d, o = c
    for key, items in (("app", [a]), ("ver", v), ("dec", [d]), ("out", [o])):
        p = root / FILES[key]
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(x) for x in items) + (tail if key == "out" else "\n"))


def store(db, run, cases, weight=1.0):
    for a, v, d, o in cases:
        truth = {"application_id": a["application_id"], "case_id": "C", "is_fraud": True, "fraud_types": o["fraud_types"],
                 "manipulations": [{"type": t, "intensity": .5} for t in o["fraud_types"]], "source": "t"}
        db.record_round(run, a, v, [d], truth, sample_weight=weight)


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_features_separate_absent_from_unchecked(self):
        write(self.d, case(1))
        f = RunReader(self.d, CFG).poll()[0]["f"]
        self.assertEqual(RunReader(self.d, CFG).poll()[0]["amt"], 90000)
        self.assertEqual(RunReader(self.d, CFG).poll()[0]["ru"], ["R-0001"])
        self.assertEqual((f["chk_field_visit"], f["chk_credit_bureau"]), (1, 0))
        self.assertNotIn("chk_identity_check", f)      # inconclusive
        self.assertNotIn("chk_registry_lookup", f)     # ไม่ได้ตรวจ
        self.assertEqual((f["ltv_high"], f["dsr_high"], f["tamper_high"], f["appraisal_gap"], f["new_job"]), (1, 0, 1, 1, 1))

    def test_check_after_decision_is_ignored(self):
        write(self.d, case(1, late=True))
        self.assertNotIn("chk_field_visit", RunReader(self.d, CFG).poll()[0]["f"])

    def test_points_skip_old_and_unfinished_lines(self):
        p = self.d / "metrics.jsonl"
        new = {"total_cases": 2000, "cases": 1000, "fraud": 400, "customer_points": 90.123, "officer_points": 300}
        p.write_text(json.dumps({"total_cases": 1000, "cases": 1000, "fraud": 1}) + "\n" + json.dumps(new) + "\n" + '{"total_c')
        self.assertEqual(read_points(p), [{"z": 2000, "n": 1000, "fraud": 400, "c": 90.12, "o": 300}])

    def test_history_joins_versions_and_current_run_once(self):
        b = self.d / "agents" / "results"
        def put(folder, at, n=2, **kw):
            folder.mkdir(parents=True, exist_ok=True)
            rows = [{"at": at, "cases": 1000, "fraud": 400, "fraud_approved": 100, "honest_eligible": 300, **kw}] * n
            (folder / "metrics.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows) + '{"half')
        put(b, "2026-01-01")
        put(b / "v2", "2026-01-02", false_alarm=30)
        (b / "v2" / "report.html").write_text("เส้นประ: เพดาน 10%", encoding="utf-8")
        (b / "v2" / "evaluation.json").write_text(json.dumps([{"customer": "c", "officer": o, "environment": "loansim-v2_1", "seeds": 3} for o in "ab"]))
        put(self.d / "live", "2026-01-03", false_alarm=30)
        h = read_history(self.d, {"v2": "x"}, self.d / "live" / "metrics.jsonl", points=1)
        self.assertEqual([(r["id"], r["world"], r["limit"], r["note"]) for r in h["runs"]], [("v1", None, None, None), ("v2", "v2.1", 10, "x"), ("now", None, None, None)])
        self.assertEqual([r["rows"] for r in h["runs"][:2]], [[[2000, 800, 200, 600, None]], [[2000, 800, 200, 600, 60]]])
        self.assertEqual([r["officer"] for r in h["fair"][0]["rows"]], ["a", "b"])
        self.assertEqual(len(read_history(self.d, None, b / "v2" / "metrics.jsonl")["runs"]), 2)

    def test_compare_keeps_only_rows_with_debt(self):
        p = self.d / "c.json"
        base = {"officer": "a", "seeds": 4, "cases_each": 10}
        p.write_text(json.dumps([base, {**base, "scenario": "normal", "default_rate": .123456}]))
        self.assertEqual(read_compare(p), [{"who": "a", "scene": "normal", "seeds": 4, "each": 10, "default_rate": .123456}])

    def test_points_carry_debt_and_main_phase(self):
        p = self.d / "m.jsonl"
        p.write_text(json.dumps({"total_cases": 9, "cases": 9, "fraud": 1, "fraud_approved": 0, "loans": 5, "defaults": 2, "phases": {"normal": 1, "recession": 8}}) + "\n")
        self.assertEqual(read_points(p), [{"z": 9, "n": 9, "fraud": 1, "k": 0, "l": 5, "d": 2, "ph": "recession"}])

    def test_false_documents_counts_only_what_the_truth_confirms(self):
        inc = lambda n: {"doc_type": "salary_slip", "fields": {"monthly_income": n}, "scan": {"tamper_score": .2}}
        own = lambda o: {"doc_type": "title_deed", "holder_national_id": "A", "fields": {"owner_national_id": o}}
        t = {"true_monthly_income": 10000, "true_owner": 0}
        ver = [{"check_type": "income_crosscheck", "result": "pass"}]
        f = lambda docs, kinds, truth=t: false_documents(docs, truth, kinds, ver)
        self.assertEqual(f([inc(15000)], ["income_inflation", "document_forgery"]), [["salary_slip", "figures_altered", 1, .2]])
        self.assertEqual(f([inc(10500)], ["income_inflation", "document_forgery"]), [])
        self.assertEqual([x[:3] for x in f([own("A")], ["ownership_fraud"])], [["title_deed", "owner_altered", 0]])
        self.assertEqual(f([own("B")], ["ownership_fraud"]), [])   # เอกสารจริงที่เผยว่าคนอื่นเป็นเจ้าของ
        self.assertEqual(f([inc(10000)], ["document_forgery", "strategic_default"]), [])
        exact = {**t, "true_altered_documents": [{"document_id": "D", "doc_type": "title_deed", "method": "lien_hidden"}]}
        self.assertEqual([x[:2] for x in f([inc(15000), {**own("A"), "document_id": "D"}], ["income_inflation", "document_forgery"], exact)], [["title_deed", "lien_hidden"]])

    def test_rings_group_by_referrer_and_branch(self):
        p = Path(tempfile.mkdtemp()) / "k.db"
        con = sqlite3.connect(p)
        con.executescript("""CREATE TABLE run (run_id, is_sample); INSERT INTO run VALUES ('r', 0);
            CREATE TABLE truth_outcome (run_id, seq); INSERT INTO truth_outcome VALUES ('r', 1);
            CREATE TABLE v_round (run_id, true_ring_id, referral_type, referrer_id, branch_id, sample_weight, result, collateral_outcome, credit_loss_thb);
            INSERT INTO v_round VALUES ('r', 'A', 'dealer', 'R1', 'B1', 1, 'fraud_approved', 'missing', 50), ('r', 'A', 'dealer', 'R1', 'B1', 4, 'fraud_blocked', NULL, NULL),
                                       ('r', NULL, 'dealer', 'R1', 'B2', 3, 'honest_approved', NULL, NULL);""")
        con.commit()
        got = DbReader(p, CFG).rings()
        self.assertEqual(got["all"], {"n": 5, "k": 1, "lost": 1, "loss": 50})
        self.assertEqual(got["rings"][0]["links"], [["dealer", "R1", "B1", 5, 1]])
        self.assertEqual(got["referrers"], {"R1": 8})   # รวมลูกค้าสุจริตที่ผู้แนะนำคนเดียวกันส่งมา

    def test_refused_offer_is_not_lent(self):
        app = {"application_id": "A", "collateral": {"type": "car"}, "loan": {"requested_amount": 9}}
        dec = {"decided_at": "2026-01-01T00:00:00+00:00", "approved_amount": 100}
        got = {o: to_round(app, [], dec, {"is_fraud": True, "result": "fraud_approved", "offer_accepted": o}, CFG) for o in (None, 1, 0)}
        self.assertEqual({o: (r["amt"], r.get("no"), "ask" in r) for o, r in got.items()}, {None: (100, None, False), 1: (100, None, False), 0: (0, 1, False)})

    def test_sham_transfer_is_a_genuine_document(self):
        docs = [{"doc_type": "vehicle_registration", "fields": {"owner_national_id": "1"}, "holder_national_id": "1"}]
        truth = {"true_owner": 0, "true_altered_documents": [], "true_transfer_status": "registered"}
        self.assertEqual(false_documents(docs, truth, ["vehicle_ring"], [{"check_type": "previous_owner_check", "result": "fail"}]), [["vehicle_registration", "sham_transfer", 3, None]])

    def test_exams_average_over_seeds(self):
        p = self.d / "e.json"
        ex = lambda *v: {"exam": [{"cases": 1000 * i, "exam_fraud_blocked_rate": x} for i, x in enumerate(v, 1)]}
        p.write_text(json.dumps([{"officer": "a", "runs": [ex(.6, .8), ex(.7, .9)]}, {"officer": "old"}]))
        self.assertEqual(read_exams(p), [{"who": "a", "seeds": 2, "at": [[1000, .65], [2000, .85]]}])

    def test_progress_splits_cases_into_thirds(self):
        p = self.d / "k.db"
        con = sqlite3.connect(p)
        con.executescript('''CREATE TABLE run (run_id, is_sample); INSERT INTO run VALUES ('r', 0);
            CREATE TABLE truth_outcome (run_id, seq); INSERT INTO truth_outcome VALUES ('r', 1);
            CREATE TABLE kn_rollup (run_id, day, fraud_types, result, n);''')
        for day, ok, no in (("d1", 20, 10), ("d2", 15, 15), ("d3", 3, 27)):
            con.executemany("INSERT INTO kn_rollup VALUES ('r', ?, '[\"b\",\"a\"]', ?, ?)", [(day, "fraud_approved", ok), (day, "fraud_blocked", no)])
        con.execute("INSERT INTO kn_rollup VALUES ('r', 'd1', '[]', 'good_approved', 99)")
        con.commit()
        want = [[20, 30], [15, 30], [3, 30]]
        self.assertEqual(DbReader(p, CFG).progress(), {"types": {"a": want, "b": want}, "sets": {"a+b": want}})

    def test_documents_sent_later_count(self):
        c = case(1)
        c[0]["documents"][0]["scan"]["tamper_score"] = .1
        c[3]["eligible_on_truth"] = False
        write(self.d, c)
        (self.d / FILES["doc"]).write_text(json.dumps({"application_id": "A1", "round": 1, "documents": [{"scan": {"tamper_score": .9}}]}) + "\n")
        r = RunReader(self.d, CFG).poll()[0]
        self.assertEqual((r["f"]["tamper_high"], r["el"]), (1, 0))

    def test_tail_and_half_written_line(self):
        r = RunReader(self.d, CFG)
        self.assertEqual(r.poll(), [])
        write(self.d, case(1), tail="")
        self.assertEqual(r.poll(), [])
        with (self.d / FILES["out"]).open("a") as f:
            f.write("\n")
        self.assertEqual([x["id"] for x in r.poll()], ["A1"])
        write(self.d, case(2))
        self.assertEqual([x["id"] for x in r.poll()], ["A2"])
        self.assertEqual(r.poll(), [])

    @unittest.skipUnless((KB / "loankb").exists(), "ไม่มีโมดูล knowledge")
    def test_db_matches_files_and_real_replaces_sample(self):
        from loankb import KnowledgeDB
        write(self.d, case(1))
        p = self.d / "k.db"
        db = KnowledgeDB(p)
        db.start_run("s", is_sample=True)
        store(db, "s", [case(1)])
        r = DbReader(p, CFG)
        self.assertTrue(r.sample)
        a, b = r.poll()[0], RunReader(self.d, CFG).poll()[0]
        a.pop("codes"), b.pop("codes"), a.pop("fd")   # ไฟล์ทดสอบไม่มี ground_truth
        self.assertEqual(a, b)
        self.assertFalse(r.truncated())
        db.start_run("real", is_sample=False)
        store(db, "real", [case(2)], weight=5.0)
        self.assertTrue(r.truncated())
        r2 = DbReader(p, CFG)
        self.assertFalse(r2.sample)
        rows = r2.poll()
        self.assertEqual([(x["id"], x["w"]) for x in rows], [("A2", 5.0)])
        self.assertEqual(r2.total(), (5, 5))
        with self.assertRaises(sqlite3.OperationalError):
            r2.con.execute("DELETE FROM run")
        db.close(); r.con.close(); r2.con.close()


if __name__ == "__main__":
    unittest.main()
