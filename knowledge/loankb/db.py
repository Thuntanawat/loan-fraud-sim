"""Write and query the knowledge DB. Records are dicts shaped as in DATA_FORMAT.md."""
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA_SQL = Path(__file__).with_name("schema.sql")
SCHEMA_VERSION = 7  # PRAGMA user_version
BKK = timezone(timedelta(hours=7))
HIDDEN_PREFIXES = ("truth_", "kn_", "post_")
# Keys that must never appear in a record the officer can see.
TRUTH_KEYS = {
    "is_fraud", "fraud_types", "manipulations", "intensity", "case_id", "strategy_id", "winner",
    "loss_exposure_thb", "eligible_on_truth", "tactics",
    "would_default", "default_type", "credit_loss_thb", "kept_thb", "profit_thb", "falsifications", "customer_agent", "customer_agent_version", "episode_no", "attempt_no",
}
# Default share of finished cases stored in full when sampling is on. Successful frauds and approved loans
# that went bad are always kept; "defaulted" overrides the share of the result.
DEFAULT_KEEP = {"defaulted": 1.0, "fraud_approved": 1.0, "fraud_blocked": 0.2, "good_rejected": 0.2, "good_approved": 0.05}

APPLICATION = {
    "application_id": "application_id", "submitted_at": "submitted_at", "branch_id": "branch_id",
    "officer_id": "officer_id", "channel": "channel",
    "applicant.applicant_id": "applicant_id", "applicant.national_id": "national_id",
    "applicant.age": "age", "applicant.province": "applicant_province",
    "applicant.occupation": "occupation", "applicant.employer_name": "employer_name",
    "applicant.months_in_job": "months_in_job",
    "applicant.declared_monthly_income": "declared_monthly_income",
    "applicant.declared_monthly_debt": "declared_monthly_debt",
    "applicant.phone_hash": "phone_hash", "applicant.address_hash": "address_hash",
    "applicant.household_size": "household_size",
    "applicant.declared_monthly_expenses": "declared_monthly_expenses",
    "applicant.months_at_address": "months_at_address",
    "collateral.collateral_id": "collateral_id", "collateral.type": "collateral_type",
    "collateral.registration_no": "registration_no", "collateral.province": "collateral_province",
    "collateral.declared_owner_national_id": "declared_owner_national_id",
    "collateral.declared_lien": "declared_lien", "collateral.attributes": "collateral_attributes",
    "collateral.appraisal.appraised_value": "appraised_value",
    "collateral.appraisal.reference_value": "reference_value",
    "collateral.appraisal.appraiser_id": "appraiser_id",
    "collateral.appraisal.method": "appraisal_method",
    "loan.purpose": "purpose", "loan.requested_amount": "requested_amount",
    "loan.term_months": "term_months", "loan.annual_rate": "annual_rate",
    "loan.upfront_fees": "upfront_fees", "loan.monthly_installment": "monthly_installment",
    "economy.phase": "economy_phase", "economy.recession": "recession",
    "economy.income_index": "income_index", "economy.cost_index": "cost_index",
    "economy.fuel_index": "fuel_index", "economy.aid_per_adult": "aid_per_adult",
    "referral.type": "referral_type", "referral.referrer_id": "referrer_id",
    "collateral.holding.months_held": "months_held", "collateral.holding.acquired_from": "acquired_from",
}
DOCUMENT = {
    "document_id": "document_id", "doc_type": "doc_type", "issuer": "issuer",
    "issued_date": "issued_date", "holder_national_id": "holder_national_id",
    "scan.tamper_score": "tamper_score", "scan.legibility": "legibility", "fields": "fields_json",
}
VERIFICATION = {
    "verification_id": "verification_id", "application_id": "application_id",
    "check_type": "check_type", "round": "round", "completed_at": "completed_at",
    "result": "result", "findings": "findings_json", "cost_thb": "cost_thb",
}
DECISION = {
    "decision_id": "decision_id", "application_id": "application_id", "round": "round",
    "decided_at": "decided_at", "decided_by": "decided_by", "outcome": "outcome",
    "is_final": "is_final", "metrics.ltv": "ltv", "metrics.dsr": "dsr", "metrics.irr": "irr",
    "metrics.verified_monthly_income": "verified_monthly_income",
    "metrics.total_monthly_debt": "total_monthly_debt",
    "metrics.collateral_value_used": "collateral_value_used",
    "requested_checks": "requested_checks", "approved_amount": "approved_amount",
    "fraud_score": "fraud_score", "score_threshold": "score_threshold", "top_features": "top_features",
    "requested_documents": "requested_documents", "metrics.cash_surplus_ratio": "cash_surplus_ratio",
    "approved_terms": "approved_terms",
}
REASON = {k: k for k in ("code", "effect", "message_th", "metric", "value", "threshold", "config_key")}
TRUTH = {
    "application_id": "application_id", "case_id": "case_id", "is_fraud": "is_fraud",
    "source": "customer_agent", "agent_version": "customer_agent_version",
    "strategy_id": "strategy_id", "episode_no": "episode_no", "attempt_no": "attempt_no",
    "true_monthly_income": "true_monthly_income", "true_occupation": "true_occupation",
    "true_monthly_debt": "true_monthly_debt", "true_collateral_value": "true_collateral_value",
    "true_owner": "true_owner", "true_lien": "true_lien", "tactics": "tactics",
    "true_monthly_expenses": "true_monthly_expenses", "true_household_aid": "true_household_aid",
    "true_income_shock": "true_income_shock", "true_financial_pressure": "true_financial_pressure",
    "true_ring_id": "true_ring_id", "true_transfer_status": "true_transfer_status",
    "true_altered_documents": "true_altered_documents",
}
REPAYMENT = {k: k for k in ("application_id", "statuses", "months_paid", "defaulted", "default_month",
                            "outstanding_thb", "recovered_thb", "known_at", "collateral_outcome", "disbursed_thb",
                            "second_part_released")}
FALSIFICATION = {
    "item": "item", "is_document": "is_document", "method": "method", "fraud_type": "fraud_type",
    "declared": "declared", "actual": "actual", "certain": "certain", "gap": "gap",
    "detection": "detection_json", "signals": "signals_json", "summary_th": "summary_th",
}
JSON_COLUMNS = {"collateral_attributes", "fields_json", "findings_json", "requested_checks",
                "requested_documents", "top_features", "tactics", "true_altered_documents",
                "approved_terms"}
OUTCOME = {k: k for k in ("eligible_on_truth", "would_default", "default_type", "defaulted",
                          "credit_loss_thb", "kept_thb", "profit_thb", "offer_accepted")}
# Columns added after 0.1, by table: older files may hold these values in extra_json.
LATER_COLUMNS = {
    "obs_application": ("household_size", "declared_monthly_expenses", "months_at_address", "economy_phase",
                        "recession", "income_index", "cost_index", "fuel_index", "aid_per_adult",
                        "referral_type", "referrer_id", "months_held", "acquired_from"),
    "post_repayment": ("collateral_outcome", "disbursed_thb", "second_part_released"),
    "obs_decision": ("requested_documents", "cash_surplus_ratio", "approved_terms"),
    "truth_label": ("tactics", "true_monthly_expenses", "true_household_aid", "true_income_shock",
                    "true_financial_pressure", "true_ring_id", "true_transfer_status", "true_altered_documents"),
    "truth_outcome": tuple(OUTCOME),
}
MAPPINGS = {"obs_application": APPLICATION, "obs_decision": DECISION, "truth_label": TRUTH, "truth_outcome": OUTCOME,
            "post_repayment": REPAYMENT}
# Consumed elsewhere or constant, so not repeated in extra_json.
HANDLED = {"schema_version", "documents", "reasons", "fraud_types", "manipulations"}


class ConflictError(ValueError):
    """The same id was written before with different content."""


class LeakageError(ValueError):
    """Hidden truth was found in a record the officer can see."""


def now():
    return datetime.now(BKK).isoformat(timespec="milliseconds")


def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _cell(value):
    if isinstance(value, bool):
        return int(value)
    return dumps(value) if isinstance(value, (dict, list)) else value


def flatten(record, mapping):
    """Map a nested record to columns; fields the schema does not know go to extra_json."""
    row, extra = {column: None for column in mapping.values()}, {}

    def walk(node, prefix):
        for key, value in node.items():
            path = prefix + key
            if path in mapping:
                row[mapping[path]] = _cell(value)
            elif path in HANDLED:
                continue
            elif isinstance(value, dict) and any(p.startswith(path + ".") for p in mapping):
                walk(value, path + ".")
            else:
                extra[path] = value

    walk(record, "")
    row["extra_json"] = dumps(extra) if extra else None
    return row


def unflatten(row, mapping):
    """Rebuild a record from its columns. Empty columns are left out; booleans come back as 0 or 1."""
    values = {path: json.loads(row[column]) if column in JSON_COLUMNS else row[column]
              for path, column in mapping.items() if row[column] is not None}
    values.update(json.loads(row["extra_json"] or "{}"))
    record = {}
    for path, value in values.items():
        *parents, leaf = path.split(".")
        node = record
        for p in parents:
            node = node.setdefault(p, {})
        node[leaf] = value
    return record


def assert_no_truth(record, where):
    stack = [record]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            bad = [k for k in node if k in TRUTH_KEYS or k.startswith("true_")]
            if bad:
                raise LeakageError(f"{where}: hidden fields {sorted(bad)} in an officer-visible record")
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)


def _statements(sql):
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            yield buffer
            buffer = ""


def result_of(is_fraud, final_outcome):
    if final_outcome not in ("approve", "reject"):
        raise ValueError(f"final decision must be approve or reject, got {final_outcome!r}")
    return ("fraud_" if is_fraud else "good_") + (
        "approved" if final_outcome == "approve" else "blocked" if is_fraud else "rejected")


WINNER = {"fraud_approved": "customer", "fraud_blocked": "officer",
          "good_approved": "officer", "good_rejected": "none"}


class KnowledgeDB:
    def __init__(self, path):
        self.path = str(path)
        self.con = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys = ON")
        self.con.execute("PRAGMA journal_mode = WAL")  # readers do not block the writer
        self.con.execute("PRAGMA synchronous = NORMAL")
        self._apply_schema()

    def _apply_schema(self):
        """Create the schema, or add columns an older file lacks. Existing data is kept."""
        def version():
            return self.con.execute("PRAGMA user_version").fetchone()[0]

        if version() == SCHEMA_VERSION:
            return
        sql = SCHEMA_SQL.read_text(encoding="utf-8")
        with self.transaction():
            if version() > SCHEMA_VERSION:
                raise RuntimeError(f"{self.path} was written by a newer loankb")
            have = {r[0] for r in self.con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            wanted = sqlite3.connect(":memory:")
            wanted.executescript(sql)
            for (table,) in wanted.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"):
                if table not in have:
                    continue
                old = {r[1] for r in self.con.execute(f"PRAGMA table_info({table})")}
                for _, column, kind, notnull, default, _ in wanted.execute(f"PRAGMA table_info({table})").fetchall():
                    if column not in old:
                        rule = (" NOT NULL" if notnull else "") + (f" DEFAULT {default}" if default is not None else "")
                        self.con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}{rule}")
            for table in set(LATER_COLUMNS) & have:
                self._backfill(table)
            for (view,) in self.con.execute("SELECT name FROM sqlite_master WHERE type = 'view'").fetchall():
                self.con.execute(f"DROP VIEW {view}")
            for statement in _statements(sql):  # executescript would commit the transaction
                self.con.execute(statement)
            self.con.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _backfill(self, table):
        """Move values that an older version kept in extra_json to their own columns."""
        path_of = {column: path for path, column in MAPPINGS[table].items()}
        for rowid, text in self.con.execute(
                f"SELECT rowid, extra_json FROM {table} WHERE extra_json IS NOT NULL").fetchall():
            extra, moved = json.loads(text), {}
            for column in LATER_COLUMNS[table]:
                path = path_of[column]
                parent, _, child = path.rpartition(".")
                if path in extra:
                    moved[column] = _cell(extra.pop(path))
                elif isinstance(extra.get(parent), dict) and child in extra[parent]:  # e.g. the whole economy object
                    moved[column] = _cell(extra[parent].pop(child))
                    if not extra[parent]:
                        del extra[parent]
            if moved:
                moved["extra_json"] = dumps(extra) if extra else None
                self.con.execute(f"UPDATE {table} SET {', '.join(c + ' = ?' for c in moved)} WHERE rowid = ?",
                                 [*moved.values(), rowid])

    @classmethod
    def open_reader(cls, path):
        """Read-only connection for monitoring and analysis. Sees the hidden truth."""
        db = cls.__new__(cls)
        db.path = str(path)
        db.con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
        db.con.row_factory = sqlite3.Row
        return db

    @classmethod
    def open_officer(cls, path):
        """Read-only connection for the officer agent. Any read of hidden tables raises."""
        db = cls.open_reader(path)

        def guard(action, arg1, arg2, dbname, source):
            if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_PRAGMA):
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_READ and arg1.startswith(HIDDEN_PREFIXES):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        db.con.set_authorizer(guard)
        return db

    def close(self):
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def query(self, sql, params=()):
        return [dict(r) for r in self.con.execute(sql, params)]

    @contextmanager
    def transaction(self):
        if self.con.in_transaction:
            yield
            return
        self.con.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.con.execute("ROLLBACK")
            raise
        self.con.execute("COMMIT")

    def _insert(self, table, key, row, volatile=()):
        """Insert once. Returns False if the same row is stored; raises if it differs."""
        where = " AND ".join(f"{k} = ?" for k in key)
        old = self.con.execute(f"SELECT * FROM {table} WHERE {where}", [row[k] for k in key]).fetchone()
        if old is not None:
            diff = [c for c, v in row.items() if c not in volatile and old[c] != v]
            if diff:
                raise ConflictError(f"{table} {[row[k] for k in key]} already stored with different {diff}")
            return False
        self.con.execute(
            f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))
        return True

    # ---------- writing ----------
    def start_run(self, run_id, is_sample, config=None, data_schema_version="0.1"):
        with self.transaction():
            self._insert("run", ["run_id"], {
                "run_id": run_id, "is_sample": int(is_sample),
                "data_schema_version": data_schema_version, "ingested_at": now()}, ["ingested_at"])
            if config is not None:
                # run.json gains its summary when a run ends, so the newest copy wins.
                self.con.execute("INSERT INTO truth_run_config VALUES (?, ?) ON CONFLICT (run_id) "
                                 "DO UPDATE SET config_json = excluded.config_json", (run_id, dumps(config)))

    def add_application(self, run_id, rec):
        assert_no_truth(rec, "application")
        with self.transaction():
            row = {"run_id": run_id, **flatten(rec, APPLICATION), "ingested_at": now()}
            new = self._insert("obs_application", ["run_id", "application_id"], row, ["ingested_at"])
            self._add_documents(run_id, rec["application_id"], rec.get("documents", []), 0)
            return new

    def _add_documents(self, run_id, application_id, documents, received_round):
        return sum(self._insert("obs_document", ["run_id", "document_id"], {
            "run_id": run_id, "application_id": application_id, **flatten(doc, DOCUMENT),
            "received_round": received_round}) for doc in documents)

    def add_documents(self, run_id, rec):
        """Documents sent in after a request_info decision (documents_added.jsonl)."""
        assert_no_truth(rec, "documents_added")
        if rec["round"] < 1:
            raise ValueError("documents_added round starts at 1")
        with self.transaction():
            return self._add_documents(run_id, rec["application_id"], rec["documents"], rec["round"]) > 0

    def add_verification(self, run_id, rec):
        assert_no_truth(rec, "verification")
        with self.transaction():
            return self._insert("obs_verification", ["run_id", "verification_id"],
                                {"run_id": run_id, **flatten(rec, VERIFICATION)})

    def add_decision(self, run_id, rec):
        assert_no_truth(rec, "decision")
        with self.transaction():
            new = self._insert("obs_decision", ["run_id", "decision_id"],
                               {"run_id": run_id, **flatten(rec, DECISION)})
            for i, reason in enumerate(rec.get("reasons", [])):
                self._insert("obs_decision_reason", ["run_id", "decision_id", "position"], {
                    "run_id": run_id, "decision_id": rec["decision_id"], "position": i,
                    "application_id": rec["application_id"], **flatten(reason, REASON)})
            return new

    def add_repayment(self, run_id, rec):
        """How an approved loan was paid back (repayments.jsonl). Hidden from open_officer: see known_at."""
        assert_no_truth(rec, "repayment")
        with self.transaction():
            return self._insert("post_repayment", ["run_id", "application_id"],
                                {"run_id": run_id, **flatten(rec, REPAYMENT)})

    def repayments_known(self, run_id, as_of):
        """Repayment records an officer may learn from at simulated time as_of."""
        return self.query("SELECT * FROM post_repayment WHERE run_id = ? AND julianday(known_at) <= julianday(?) "
                          "ORDER BY known_at", (run_id, as_of))

    def add_truth(self, run_id, rec, sample_weight=1.0):
        kinds = {m["type"]: m.get("intensity") for m in rec.get("manipulations") or []}
        for t in rec.get("fraud_types") or []:
            kinds.setdefault(t, None)
        if bool(kinds) != bool(rec["is_fraud"]):
            raise ValueError(f"{rec['application_id']}: is_fraud disagrees with fraud_types")
        with self.transaction():
            new = self._insert("truth_label", ["run_id", "application_id"],
                               {"run_id": run_id, **flatten(rec, TRUTH), "sample_weight": sample_weight})
            for kind, intensity in kinds.items():
                self._insert("truth_manipulation", ["run_id", "application_id", "fraud_type"], {
                    "run_id": run_id, "application_id": rec["application_id"],
                    "fraud_type": kind, "intensity": intensity})
            return new

    def add_falsifications(self, run_id, rec):
        """What was false in one fraudulent application (falsifications.jsonl). Derived data: the newest copy wins."""
        key = (run_id, rec["application_id"])
        with self.transaction():
            label = self.con.execute("SELECT is_fraud FROM truth_label WHERE run_id = ? AND application_id = ?",
                                     key).fetchone()
            if label is None:
                raise ValueError(f"{key[1]}: needs truth first")
            if rec["items"] and not label["is_fraud"]:
                raise ValueError(f"{key[1]}: an honest application has falsified items")
            self.con.execute("DELETE FROM truth_falsification WHERE run_id = ? AND application_id = ?", key)
            for i, item in enumerate(rec["items"]):
                self._insert("truth_falsification", ["run_id", "application_id", "position"], {
                    "run_id": run_id, "application_id": key[1], "position": i, **flatten(item, FALSIFICATION)})
            self.con.execute("UPDATE truth_label SET n_false_items = ? WHERE run_id = ? AND application_id = ?",
                             (len(rec["items"]), *key))

    def load_case(self, run_id, application_id):
        """A stored case as DATA_FORMAT.md dicts: application, documents_added, verifications, truth."""
        def rows(table, order="rowid"):
            return self.con.execute(f"SELECT * FROM {table} WHERE run_id = ? AND application_id = ? ORDER BY {order}",
                                    (run_id, application_id)).fetchall()

        application = unflatten(rows("obs_application")[0], APPLICATION)
        documents = rows("obs_document")
        application["documents"] = [unflatten(d, DOCUMENT) for d in documents if d["received_round"] == 0]
        truth = unflatten(rows("truth_label")[0], TRUTH)
        truth["manipulations"] = [{"type": m["fraud_type"], "intensity": m["intensity"]}
                                  for m in rows("truth_manipulation")]
        truth["fraud_types"] = [m["type"] for m in truth["manipulations"]]
        return {"application": application, "truth": truth,
                "documents_added": [unflatten(d, DOCUMENT) for d in documents if d["received_round"] > 0],
                "verifications": [unflatten(v, VERIFICATION) for v in rows("obs_verification")]}

    def describe_missing(self, run_id, describe):
        """Fill in falsifications for stored frauds that have none. describe(case) returns the items."""
        with self.transaction():
            ids = [r[0] for r in self.con.execute(
                "SELECT application_id FROM truth_label WHERE run_id = ? AND is_fraud = 1 AND n_false_items IS NULL",
                (run_id,))]
            for app_id in ids:
                self.add_falsifications(run_id, {
                    "application_id": app_id, "items": describe(self.load_case(run_id, app_id))})
        return len(ids)

    def finish_round(self, run_id, application_id, outcome=None):
        """Score a decided round against the truth. A supplied outcome must agree with it."""
        with self.transaction():
            row = self.con.execute(
                "SELECT t.is_fraud, d.outcome, d.round, d.decision_id, d.approved_amount "
                "FROM truth_label t JOIN obs_decision d USING (run_id, application_id) "
                "WHERE run_id = ? AND application_id = ? AND d.is_final = 1", (run_id, application_id)).fetchone()
            if row is None:
                raise ValueError(f"{application_id}: needs truth and a final decision first")
            result = result_of(row["is_fraud"], row["outcome"])
            outcome = outcome or {}
            if outcome.get("result", result) != result:
                raise ConflictError(f"{application_id}: outcome says {outcome['result']}, records say {result}")
            codes = outcome.get("decisive_codes")
            if codes is None:
                codes = [r["code"] for r in self.con.execute(
                    "SELECT code FROM obs_decision_reason WHERE run_id = ? AND decision_id = ? "
                    "AND effect = 'reject' ORDER BY position", (run_id, row["decision_id"]))]
            cost = outcome.get("verification_cost_thb")
            if cost is None:
                cost = self.con.execute(
                    "SELECT COALESCE(SUM(cost_thb), 0) FROM obs_verification "
                    "WHERE run_id = ? AND application_id = ?", (run_id, application_id)).fetchone()[0]
            loss = outcome.get("loss_exposure_thb")
            if loss is None:
                loss = (row["approved_amount"] or 0) if result == "fraud_approved" else 0
            known = {"application_id", "case_id", "is_fraud", "fraud_types", "final_outcome", "result", "winner",
                     "rounds", "decisive_codes", "loss_exposure_thb", "verification_cost_thb",
                     "schema_version"}
            later = flatten({k: v for k, v in outcome.items() if k not in known}, OUTCOME)
            return self._insert("truth_outcome", ["run_id", "application_id"], {
                "run_id": run_id, "application_id": application_id, "result": result,
                "winner": WINNER[result], "rounds": outcome.get("rounds", row["round"]),
                "decisive_codes": dumps(sorted(codes)), "loss_exposure_thb": loss,
                "verification_cost_thb": cost, **later, "recorded_at": now()}, ["recorded_at"])

    def record_round(self, run_id, application, verifications, decisions, truth, outcome=None, sample_weight=1.0,
                     documents_added=(), repayment=None, falsifications=None):
        """Store one finished round, all or nothing. Safe to repeat."""
        app_id = application["application_id"]
        for rec in [*verifications, *decisions, *documents_added, truth, *(r for r in (outcome, repayment, falsifications) if r)]:
            if rec["application_id"] != app_id:
                raise ValueError(f"record for {rec['application_id']} in round {app_id}")
        with self.transaction():
            self.add_application(run_id, application)
            for d in documents_added:
                self.add_documents(run_id, d)
            for v in verifications:
                self.add_verification(run_id, v)
            for d in decisions:
                self.add_decision(run_id, d)
            if repayment:
                self.add_repayment(run_id, repayment)
            self.add_truth(run_id, truth, sample_weight)
            if falsifications:
                self.add_falsifications(run_id, falsifications)
            return self.finish_round(run_id, app_id, outcome)

    def record_batch(self, run_id, batch_id, cases, keep=None):
        """Store many finished rounds in one transaction; a batch_id already stored is skipped.

        cases: dicts with application, verifications, decisions, truth, optional outcome, documents_added, repayment and falsifications.
        keep: share of each result stored in full, e.g. DEFAULT_KEEP. None keeps everything.
        Every case is counted in kn_rollup; kept cases carry sample_weight = 1 / share.
        """
        keep = keep or {}
        with self.transaction():
            if self.con.execute("SELECT 1 FROM kn_batch WHERE run_id = ? AND batch_id = ?",
                                (run_id, batch_id)).fetchone():
                return 0
            kept = 0
            for case in cases:
                app, truth = case["application"], case["truth"]
                final = [d for d in case["decisions"] if d["is_final"]]
                if len(final) != 1:
                    raise ValueError(f"{app['application_id']}: needs exactly one final decision")
                result = result_of(truth["is_fraud"], final[0]["outcome"])
                outcome = case.get("outcome") or {}
                defaulted = bool(outcome.get("defaulted") or (case.get("repayment") or {}).get("defaulted"))
                share = keep["defaulted"] if defaulted and "defaulted" in keep else keep.get(result, 1.0)
                if not 0 <= share <= 1:
                    raise ValueError(f"keep share for {result} must be between 0 and 1")
                digest = hashlib.sha256(f"{run_id}|{app['application_id']}".encode()).digest()
                stored = int.from_bytes(digest[:8], "big") / 2**64 < share
                if stored:
                    self.record_round(run_id, app, case["verifications"], case["decisions"], truth,
                                      case.get("outcome"), 1 / share, case.get("documents_added", ()),
                                      case.get("repayment"), case.get("falsifications"))
                    kept += 1
                self.con.execute(
                    "INSERT INTO kn_rollup (run_id, day, collateral_type, fraud_types, officer_agent_version, result, "
                    "n, n_kept, n_defaulted, credit_loss_thb) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?) "
                    "ON CONFLICT DO UPDATE SET n = n + 1, n_kept = n_kept + excluded.n_kept, "
                    "n_defaulted = n_defaulted + excluded.n_defaulted, "
                    "credit_loss_thb = credit_loss_thb + excluded.credit_loss_thb",
                    (run_id, final[0]["decided_at"][:10], app["collateral"]["type"],
                     dumps(sorted(set(truth.get("fraud_types") or []))), final[0]["decided_by"], result, int(stored),
                     int(defaulted), outcome.get("credit_loss_thb") or 0))
            self.con.execute("INSERT INTO kn_batch VALUES (?, ?, ?, ?)", (run_id, batch_id, len(cases), now()))
            return kept

    def add_lesson(self, run_id, application_id, side, author, text):
        with self.transaction():
            return self.con.execute(
                "INSERT OR IGNORE INTO kn_lesson (run_id, application_id, side, author, lesson_text, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)", (run_id, application_id, side, author, text, now())).rowcount == 1

    def import_run(self, run_dir, is_sample):
        """Load runs/<run_id>/ JSONL files. Safe to repeat while the run is still writing."""
        run_dir = Path(run_dir).resolve()
        config = run_dir / "run.json"
        run_id = run_dir.name

        def read(name):
            path = run_dir / name
            if not path.exists():
                return
            with path.open(encoding="utf-8") as f:
                for line in f:
                    if line.endswith("\n") and line.strip():  # a line without newline is still being written
                        yield json.loads(line)

        added, waiting = 0, 0
        # Read dependants first, so every record read here has its parent on disk by the time we read that.
        outcomes = {o["application_id"]: o for o in read("truth/outcomes.jsonl")}
        decisions = list(read("officer/decisions.jsonl"))
        verifications = list(read("officer/verifications.jsonl"))
        documents = list(read("officer/documents_added.jsonl"))
        falsified = list(read("truth/falsifications.jsonl"))
        repayments = list(read("officer/repayments.jsonl"))
        truths = list(read("truth/ground_truth.jsonl"))
        with self.transaction():
            self.start_run(run_id, is_sample, json.loads(config.read_text(encoding="utf-8")) if config.exists() else None)
            known = set()
            for rec in read("officer/applications.jsonl"):
                self.add_application(run_id, rec)
                known.add(rec["application_id"])
            final, labelled = [], set()
            for records, add in ((documents, self.add_documents), (verifications, self.add_verification), (decisions, self.add_decision),
                                 (repayments, self.add_repayment),
                                 (truths, self.add_truth), (falsified, self.add_falsifications)):
                for rec in records:
                    if rec["application_id"] not in known:
                        waiting += 1
                        continue
                    add(run_id, rec)
                    if add == self.add_decision and rec["is_final"]:
                        final.append(rec["application_id"])
                    if add == self.add_truth:
                        labelled.add(rec["application_id"])
            done = [a for a in final if a in labelled and a in outcomes]
            for app_id in done:
                added += self.finish_round(run_id, app_id, outcomes[app_id])
        return {"run_id": run_id, "applications": len(known), "new_finished_rounds": added,
                "unfinished": len(known) - len(done), "records_without_application": waiting}

    def snapshot(self, target):
        """Write a compact, consistent copy, safe while others are writing."""
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp) / "snapshot.db"
            self.con.execute("VACUUM INTO ?", (str(local),))
            part = target.with_name(target.name + ".part")
            shutil.copyfile(local, part)
            os.replace(part, target)
