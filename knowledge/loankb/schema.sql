-- loan-sim knowledge DB, schema 0.7 (SQLite). Prefix บอกว่าใครเห็นได้:
--   post_  = รู้หลังอนุมัติไปแล้วหลายเดือน
--   obs_   = รู้ได้ตอนตัดสินใจ   truth_ = เฉลยซ่อน   kn_ / v_ = สรุปหลังจบรอบ (ใช้เฉลย)
CREATE TABLE IF NOT EXISTS run (
  run_id TEXT PRIMARY KEY,
  is_sample INTEGER NOT NULL CHECK (is_sample IN (0,1)),
  data_schema_version TEXT,
  ingested_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS obs_application (
  run_id TEXT NOT NULL REFERENCES run(run_id),
  application_id TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  branch_id TEXT NOT NULL,
  officer_id TEXT,
  channel TEXT,
  applicant_id TEXT, national_id TEXT, age INTEGER, applicant_province TEXT,
  occupation TEXT, employer_name TEXT, months_in_job INTEGER,
  declared_monthly_income INTEGER, declared_monthly_debt INTEGER,
  phone_hash TEXT, address_hash TEXT,
  household_size INTEGER, declared_monthly_expenses INTEGER, months_at_address INTEGER,
  collateral_id TEXT, collateral_type TEXT NOT NULL, registration_no TEXT,
  collateral_province TEXT, declared_owner_national_id TEXT, declared_lien INTEGER,
  collateral_attributes TEXT,
  appraised_value INTEGER, reference_value INTEGER, appraiser_id TEXT, appraisal_method TEXT,
  purpose TEXT, requested_amount INTEGER, term_months INTEGER, annual_rate REAL,
  upfront_fees INTEGER, monthly_installment INTEGER,
  economy_phase TEXT, recession REAL, income_index REAL, cost_index REAL, fuel_index REAL, aid_per_adult INTEGER,
  referral_type TEXT, referrer_id TEXT, months_held INTEGER, acquired_from TEXT,
  extra_json TEXT,
  ingested_at TEXT NOT NULL,
  PRIMARY KEY (run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_app_time ON obs_application(submitted_at);
CREATE INDEX IF NOT EXISTS ix_app_coll ON obs_application(collateral_type, branch_id);

CREATE TABLE IF NOT EXISTS obs_document (
  run_id TEXT NOT NULL, application_id TEXT NOT NULL, document_id TEXT NOT NULL,
  doc_type TEXT NOT NULL, issuer TEXT, issued_date TEXT, holder_national_id TEXT,
  tamper_score REAL, legibility REAL, fields_json TEXT, extra_json TEXT,
  received_round INTEGER NOT NULL DEFAULT 0,  -- 0 = มากับใบสมัคร, n = ส่งเพิ่มหลังคำตัดสินรอบ n
  PRIMARY KEY (run_id, document_id),
  FOREIGN KEY (run_id, application_id) REFERENCES obs_application(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_doc_app ON obs_document(run_id, application_id);

CREATE TABLE IF NOT EXISTS obs_verification (
  run_id TEXT NOT NULL, verification_id TEXT NOT NULL, application_id TEXT NOT NULL,
  check_type TEXT NOT NULL, round INTEGER, completed_at TEXT NOT NULL,
  result TEXT NOT NULL CHECK (result IN ('pass','fail','inconclusive')),
  findings_json TEXT, cost_thb INTEGER, extra_json TEXT,
  PRIMARY KEY (run_id, verification_id),
  FOREIGN KEY (run_id, application_id) REFERENCES obs_application(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_ver_app ON obs_verification(run_id, application_id);

CREATE TABLE IF NOT EXISTS obs_decision (
  run_id TEXT NOT NULL, decision_id TEXT NOT NULL, application_id TEXT NOT NULL,
  round INTEGER NOT NULL, decided_at TEXT NOT NULL,
  decided_by TEXT NOT NULL,
  outcome TEXT NOT NULL CHECK (outcome IN ('approve','reject','request_info')),
  is_final INTEGER NOT NULL CHECK (is_final IN (0,1)),
  ltv REAL, dsr REAL, irr REAL,
  verified_monthly_income INTEGER, total_monthly_debt INTEGER, collateral_value_used INTEGER,
  requested_checks TEXT, approved_amount INTEGER,
  fraud_score REAL, score_threshold REAL, top_features TEXT, requested_documents TEXT,
  cash_surplus_ratio REAL, approved_terms TEXT, extra_json TEXT,
  PRIMARY KEY (run_id, decision_id),
  FOREIGN KEY (run_id, application_id) REFERENCES obs_application(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_dec_app ON obs_decision(run_id, application_id, round);
CREATE UNIQUE INDEX IF NOT EXISTS ux_dec_final ON obs_decision(run_id, application_id) WHERE is_final = 1;

CREATE TABLE IF NOT EXISTS obs_decision_reason (
  run_id TEXT NOT NULL, decision_id TEXT NOT NULL, position INTEGER NOT NULL,
  application_id TEXT NOT NULL,
  code TEXT NOT NULL, effect TEXT NOT NULL, message_th TEXT,
  metric TEXT, value REAL, threshold REAL, config_key TEXT, extra_json TEXT,
  PRIMARY KEY (run_id, decision_id, position),
  FOREIGN KEY (run_id, decision_id) REFERENCES obs_decision(run_id, decision_id)
);
CREATE INDEX IF NOT EXISTS ix_reason_app ON obs_decision_reason(run_id, application_id);
CREATE INDEX IF NOT EXISTS ix_reason_code ON obs_decision_reason(code);

-- ---------- เฉลยซ่อน ----------
CREATE TABLE IF NOT EXISTS truth_run_config (
  run_id TEXT PRIMARY KEY REFERENCES run(run_id), config_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS truth_label (
  run_id TEXT NOT NULL, application_id TEXT NOT NULL,
  case_id TEXT, is_fraud INTEGER NOT NULL CHECK (is_fraud IN (0,1)),
  customer_agent TEXT, customer_agent_version TEXT, strategy_id TEXT,
  episode_no INTEGER, attempt_no INTEGER,
  sample_weight REAL NOT NULL DEFAULT 1 CHECK (sample_weight >= 1),
  true_monthly_income INTEGER, true_occupation TEXT, true_monthly_debt INTEGER,
  true_collateral_value INTEGER, true_owner INTEGER, true_lien INTEGER, tactics TEXT,
  true_monthly_expenses INTEGER, true_household_aid INTEGER, true_income_shock INTEGER, true_financial_pressure REAL,
  true_ring_id TEXT, true_transfer_status TEXT, true_altered_documents TEXT,
  n_false_items INTEGER,  -- NULL = ยังไม่ได้แยกรายละเอียดการปลอม
  extra_json TEXT,
  PRIMARY KEY (run_id, application_id),
  FOREIGN KEY (run_id, application_id) REFERENCES obs_application(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_truth_strategy ON truth_label(strategy_id);
CREATE TABLE IF NOT EXISTS truth_manipulation (
  run_id TEXT NOT NULL, application_id TEXT NOT NULL,
  fraud_type TEXT NOT NULL, intensity REAL,
  PRIMARY KEY (run_id, application_id, fraud_type),
  FOREIGN KEY (run_id, application_id) REFERENCES truth_label(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_manip_type ON truth_manipulation(fraud_type);
-- อะไรเท็จ เท็จแบบไหน และทำไมจึงพบหรือไม่พบ (1 แถวต่อ 1 รายการในใบทุจริต)
CREATE TABLE IF NOT EXISTS truth_falsification (
  run_id TEXT NOT NULL, application_id TEXT NOT NULL, position INTEGER NOT NULL,
  item TEXT NOT NULL, is_document INTEGER NOT NULL CHECK (is_document IN (0,1)),
  method TEXT NOT NULL, fraud_type TEXT NOT NULL,
  declared, actual, certain INTEGER,
  gap TEXT NOT NULL, detection_json TEXT, signals_json TEXT, summary_th TEXT, extra_json TEXT,
  PRIMARY KEY (run_id, application_id, position),
  FOREIGN KEY (run_id, application_id) REFERENCES truth_label(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_false_item ON truth_falsification(item, method);
CREATE TABLE IF NOT EXISTS truth_outcome (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,      -- ลำดับรอบที่จบแล้ว เพิ่มขึ้นเสมอ
  run_id TEXT NOT NULL, application_id TEXT NOT NULL,
  result TEXT NOT NULL CHECK (result IN ('fraud_approved','fraud_blocked','good_approved','good_rejected')),
  winner TEXT NOT NULL, rounds INTEGER,
  decisive_codes TEXT NOT NULL,
  loss_exposure_thb INTEGER, verification_cost_thb INTEGER,
  recorded_at TEXT NOT NULL,
  eligible_on_truth INTEGER, extra_json TEXT,
  would_default INTEGER, default_type TEXT, defaulted INTEGER,
  credit_loss_thb INTEGER, kept_thb INTEGER, profit_thb INTEGER, offer_accepted INTEGER,
  UNIQUE (run_id, application_id),
  FOREIGN KEY (run_id, application_id) REFERENCES truth_label(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_outcome_result ON truth_outcome(result);

-- ประวัติผ่อนของใบที่อนุมัติ รู้ได้ตั้งแต่ known_at เป็นต้นไป
CREATE TABLE IF NOT EXISTS post_repayment (
  run_id TEXT NOT NULL, application_id TEXT NOT NULL,
  statuses TEXT NOT NULL, months_paid INTEGER NOT NULL,
  defaulted INTEGER NOT NULL CHECK (defaulted IN (0,1)), default_month INTEGER,
  outstanding_thb INTEGER, recovered_thb INTEGER, known_at TEXT NOT NULL, extra_json TEXT,
  collateral_outcome TEXT, disbursed_thb INTEGER, second_part_released INTEGER,
  PRIMARY KEY (run_id, application_id),
  FOREIGN KEY (run_id, application_id) REFERENCES obs_application(run_id, application_id)
);
CREATE INDEX IF NOT EXISTS ix_repay_known ON post_repayment(known_at);

-- บทเรียนที่ agent หรือคนเขียนหลังจบรอบ
CREATE TABLE IF NOT EXISTS kn_lesson (
  lesson_id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL, application_id TEXT NOT NULL,
  side TEXT NOT NULL CHECK (side IN ('officer','customer')),
  author TEXT NOT NULL, lesson_text TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE (run_id, application_id, side, author, lesson_text),
  FOREIGN KEY (run_id, application_id) REFERENCES truth_outcome(run_id, application_id)
);

-- นับทุกรอบที่ส่งเข้ามา รวมรอบที่สุ่มไม่เก็บรายละเอียด
CREATE TABLE IF NOT EXISTS kn_rollup (
  run_id TEXT NOT NULL REFERENCES run(run_id), day TEXT NOT NULL, collateral_type TEXT NOT NULL,
  fraud_types TEXT NOT NULL, officer_agent_version TEXT NOT NULL, result TEXT NOT NULL,
  n INTEGER NOT NULL, n_kept INTEGER NOT NULL,
  n_defaulted INTEGER NOT NULL DEFAULT 0, credit_loss_thb INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (run_id, day, collateral_type, fraud_types, officer_agent_version, result)
);
CREATE TABLE IF NOT EXISTS kn_batch (
  run_id TEXT NOT NULL REFERENCES run(run_id), batch_id TEXT NOT NULL,
  n_cases INTEGER NOT NULL, recorded_at TEXT NOT NULL,
  PRIMARY KEY (run_id, batch_id)
);

-- ---------- views ----------
-- สัญญาณที่เจ้าหน้าที่พบ ไม่มีเฉลย (1 แถวต่อสัญญาณ)
CREATE VIEW IF NOT EXISTS v_signal AS
  SELECT DISTINCT run_id, application_id, 'reason' AS source, code AS signal
    FROM obs_decision_reason WHERE effect <> 'pass'
  UNION
  SELECT DISTINCT v.run_id, v.application_id, 'check', 'CHECK_FAIL:' || v.check_type
    FROM obs_verification v
    WHERE v.result = 'fail' AND NOT EXISTS (SELECT 1 FROM obs_decision d
      WHERE d.run_id = v.run_id AND d.application_id = v.application_id
        AND d.is_final = 1 AND julianday(v.completed_at) > julianday(d.decided_at));

-- 1 แถวต่อรอบที่จบแล้ว พร้อมเฉลย: ใช้กับ monitoring และการวิเคราะห์
CREATE VIEW IF NOT EXISTS v_round AS
  SELECT o.seq, o.run_id, o.application_id, r.is_sample,
    a.submitted_at, d.decided_at, o.recorded_at,
    a.collateral_type, a.branch_id, a.occupation, a.requested_amount,
    d.ltv, d.dsr, d.irr, d.outcome AS decision, d.approved_amount,
    d.fraud_score, d.score_threshold, d.top_features,
    (SELECT json_group_array(signal) FROM (SELECT signal FROM v_signal s
       WHERE s.run_id = o.run_id AND s.application_id = o.application_id ORDER BY signal)) AS signals,
    (SELECT json_group_array(check_type) FROM (SELECT DISTINCT check_type FROM obs_verification v
       WHERE v.run_id = o.run_id AND v.application_id = o.application_id ORDER BY check_type)) AS checks_run,
    t.is_fraud,
    (SELECT json_group_array(fraud_type) FROM (SELECT fraud_type FROM truth_manipulation m
       WHERE m.run_id = o.run_id AND m.application_id = o.application_id ORDER BY fraud_type)) AS fraud_types,
    t.case_id, t.strategy_id, t.episode_no, t.attempt_no, t.sample_weight, t.customer_agent, t.customer_agent_version,
    d.decided_by AS officer_agent_version,
    o.result, o.winner, o.rounds, o.decisive_codes, o.loss_exposure_thb, o.verification_cost_thb,
    o.eligible_on_truth, t.tactics,
    a.economy_phase, o.would_default, o.default_type, o.defaulted,
    o.credit_loss_thb, o.kept_thb, o.profit_thb,
    t.n_false_items,
    (SELECT json_group_array(summary_th) FROM (SELECT summary_th FROM truth_falsification f
       WHERE f.run_id = o.run_id AND f.application_id = o.application_id ORDER BY position)) AS falsifications,
    a.referral_type, a.referrer_id, t.true_ring_id,
    (SELECT collateral_outcome FROM post_repayment p
       WHERE p.run_id = o.run_id AND p.application_id = o.application_id) AS collateral_outcome,
    d.approved_terms, o.offer_accepted
  FROM truth_outcome o
  JOIN run r ON r.run_id = o.run_id
  JOIN obs_application a ON a.run_id = o.run_id AND a.application_id = o.application_id
  JOIN truth_label t ON t.run_id = o.run_id AND t.application_id = o.application_id
  JOIN obs_decision d ON d.run_id = o.run_id AND d.application_id = o.application_id AND d.is_final = 1;

-- knowledge: วิธีที่ป้องกันสำเร็จ (defence) และวิธีทุจริตที่ผ่าน (attack)
CREATE VIEW IF NOT EXISTS kn_pattern AS
  SELECT CASE result WHEN 'fraud_blocked' THEN 'defence' ELSE 'attack' END AS kind,
    is_sample, collateral_type, fraud_types, decisive_codes,
    COUNT(*) AS n, SUM(sample_weight) AS n_weighted,
    SUM(loss_exposure_thb * sample_weight) AS loss_exposure_thb,
    MIN(seq) AS first_seq, MAX(seq) AS last_seq
  FROM v_round WHERE is_fraud = 1
  GROUP BY 1, 2, 3, 4, 5;

-- อัตราที่ทุจริตแต่ละแบบผ่านอนุมัติ (ถ่วงน้ำหนักการสุ่มเก็บแล้ว)
CREATE VIEW IF NOT EXISTS kn_fraud_type_rate AS
  SELECT r.is_sample, m.fraud_type, a.collateral_type, COUNT(*) AS n,
    SUM(o.result = 'fraud_approved') AS n_approved,
    ROUND(SUM((o.result = 'fraud_approved') * t.sample_weight) / SUM(t.sample_weight), 4) AS approve_rate
  FROM truth_manipulation m
  JOIN truth_label t USING (run_id, application_id)
  JOIN truth_outcome o USING (run_id, application_id)
  JOIN obs_application a USING (run_id, application_id)
  JOIN run r USING (run_id)
  GROUP BY 1, 2, 3;

-- หนี้เสียและกำไรของใบที่อนุมัติ (เฉพาะการรันที่มีการผ่อน, ถ่วงน้ำหนักการสุ่มเก็บแล้ว)
CREATE VIEW IF NOT EXISTS kn_credit_result AS
  SELECT is_sample, economy_phase, collateral_type, is_fraud, COUNT(*) AS n_approved,
    SUM(defaulted) AS n_defaulted,
    ROUND(SUM(defaulted * sample_weight) / SUM(sample_weight), 4) AS default_rate,
    SUM(credit_loss_thb * sample_weight) AS credit_loss_thb,
    SUM(profit_thb * sample_weight) AS profit_thb
  FROM v_round WHERE decision = 'approve' AND would_default IS NOT NULL AND offer_accepted IS NOT 0
  GROUP BY 1, 2, 3, 4;

-- รายการเท็จทีละรายการ พร้อมผลของใบสมัคร
CREATE VIEW IF NOT EXISTS v_falsification AS
  SELECT o.seq, r.is_sample, f.run_id, f.application_id, f.position, a.collateral_type, a.branch_id,
    a.requested_amount, o.result, f.item, f.is_document, f.method, f.fraud_type, f.declared, f.actual,
    f.certain, f.gap, f.detection_json, f.signals_json, f.summary_th,
    t.customer_agent_version, t.sample_weight
  FROM truth_falsification f
  JOIN truth_label t USING (run_id, application_id)
  JOIN truth_outcome o USING (run_id, application_id)
  JOIN obs_application a USING (run_id, application_id)
  JOIN run r USING (run_id);

-- อะไรปลอม ปลอมแบบไหน ผ่านบ่อยแค่ไหน และใบที่ผ่านนั้นผ่านเพราะอะไร
CREATE VIEW IF NOT EXISTS kn_falsification AS
  SELECT run_id, is_sample, is_document, item, method, COUNT(*) AS n, SUM(sample_weight) AS n_weighted,
    SUM(result = 'fraud_approved') AS n_approved,
    ROUND(SUM((result = 'fraud_approved') * sample_weight) / SUM(sample_weight), 4) AS approve_rate,
    SUM(result = 'fraud_approved' AND gap = 'not_checked') AS passed_not_checked,
    SUM(result = 'fraud_approved' AND gap = 'checked_but_missed') AS passed_checked_but_missed,
    SUM(result = 'fraud_approved' AND gap = 'no_direct_check') AS passed_no_direct_check,
    SUM(result = 'fraud_approved' AND gap = 'found') AS passed_although_found
  FROM v_falsification GROUP BY 1, 2, 3, 4, 5;

-- ขบวนการจัดหารถทีละขบวนการ (จำนวนใบถ่วงน้ำหนักการสุ่มเก็บแล้ว)
CREATE VIEW IF NOT EXISTS kn_ring AS
  SELECT run_id, is_sample, true_ring_id, COUNT(*) AS n, SUM(sample_weight) AS n_weighted,
    SUM(result = 'fraud_approved') AS n_approved,
    COUNT(DISTINCT branch_id) AS n_branches, COUNT(DISTINCT referrer_id) AS n_referrers,
    COALESCE(SUM(collateral_outcome IN ('missing', 'claimed')), 0) AS n_vehicle_lost,
    SUM(credit_loss_thb * sample_weight) AS credit_loss_thb,
    MIN(submitted_at) AS first_at, MAX(submitted_at) AS last_at
  FROM v_round WHERE true_ring_id IS NOT NULL GROUP BY 1, 2, 3;
