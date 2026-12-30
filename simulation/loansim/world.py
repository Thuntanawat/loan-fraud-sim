"""โลกจำลอง: สร้างใบสมัคร เก็บเฉลยไว้ภายใน และตอบผลตรวจสอบแบบมี noise"""
import copy
import math
import random
from collections import OrderedDict
from datetime import datetime, timedelta
from itertools import accumulate, islice

from .codes import CHANNELS, COLLATERAL_TYPES, TACTICS, VEHICLE_TYPES, fraud_types
from .config import load_config
from .economy import Economy
from .finance import installment
from .policy import INCOME_DOCS, required_documents
from .repayment import simulate

STATE_VERSION = 1   # เพิ่มเลขเมื่อโครงสร้างที่ export_state เก็บเปลี่ยน


class LoanSim:
    def __init__(self, cfg=None, seed=0):
        self.cfg = cfg or load_config()
        self.seed = seed
        self._rng = random.Random(f"world-{seed}")
        self._now = datetime.fromisoformat(self.cfg["world"]["start"])
        self._records = OrderedDict()   # application_id -> สถานะภายใน รวมเฉลย
        self._index = {}                # ("collateral", เลขทะเบียน) ฯลฯ -> [application_id]
        self._ring = [(self._hex("ph-", 8), self._hex("ad-", 8)) for _ in range(self.cfg["fraud"]["ring_contacts"])]
        self._v2 = self.cfg["world"].get("version", 1) >= 2
        self._economy = Economy(self.cfg) if "economy" in self.cfg else None
        self._v5 = self.cfg["world"].get("version", 1) >= 5
        self._crooked = None            # นายจ้างและผู้ประเมินที่ร่วมมือ (เฉพาะ v2)
        if self._v2:
            w = self.cfg["world"]
            self._employer_cum = list(accumulate((i + 1) ** -w["employer_size_skew"] for i in range(w["employers"])))
            self._crooked = {
                "employers": [[self._small_employer(), 0] for _ in range(self.cfg["fraud"]["colluding_employers"])],
                "appraisers": {b: [self._rng.randint(1, w["appraisers_per_branch"]), 0] for b in w["branches"]}}

        if self._v5:
            size = self.cfg["world"]["referrers"]
            self._referrer_cum = list(accumulate((i + 1) ** -self.cfg["world"]["referrer_size_skew"] for i in range(size)))
            self._crooked["rings"] = [self._new_ring() for _ in range(self.cfg["fraud"]["vehicle_rings"])]

    # ---------- API สำหรับฝั่งลูกค้าและผู้คุมการทดลอง ----------

    def honest_application(self, collateral_type=None, branch_id=None):
        """คืน (application, truth) ของลูกค้าสุจริต 1 ใบ"""
        apps, truths = self._build([], "generator", None, collateral_type, branch_id)
        return apps[0], truths[0]

    def fraud_applications(self, manipulations, source="generator", strategy_id=None,
                           collateral_type=None, branch_id=None, tactics=None):
        """คืน (applications, truths) ของแผนทุจริต 1 แผน; double_pledge และ loan_stacking ได้หลายใบ"""
        if not manipulations:
            raise ValueError("ต้องมี manipulation อย่างน้อย 1 อย่าง")
        for m in manipulations:
            if m["type"] not in fraud_types(self.cfg):
                raise ValueError(f"ไม่รู้จัก fraud type: {m['type']} (บางแบบมีเฉพาะ profile v2)")
            if not 0 <= m["intensity"] <= 1:
                raise ValueError("intensity ต้องอยู่ระหว่าง 0 ถึง 1")
        if len({m["type"] for m in manipulations}) != len(manipulations):
            raise ValueError("fraud type ซ้ำกันในแผนเดียว")
        if collateral_type in ("land", "housing") and any(m["type"] == "vehicle_ring" for m in manipulations):
            raise ValueError("vehicle_ring ใช้ได้กับยานพาหนะเท่านั้น")
        if tactics:
            self._validate_tactics(tactics)
        return self._build(manipulations, source, strategy_id, collateral_type, branch_id, tactics)

    def _validate_tactics(self, tactics):
        if not self._v2:
            raise ValueError("tactics ใช้ได้เฉพาะ profile v2")
        unknown = set(tactics) - set(TACTICS)
        if unknown:
            raise ValueError(f"ไม่รู้จัก tactics: {sorted(unknown)}")
        if not 0 <= tactics.get("ask_level", 0) <= 1:
            raise ValueError("ask_level ต้องอยู่ระหว่าง 0 ถึง 1")
        if not 0 <= tactics.get("pledge_gap_hours", 0) <= 72:
            raise ValueError("pledge_gap_hours ต้องอยู่ระหว่าง 0 ถึง 72")
        if tactics.get("channel", CHANNELS[0]) not in CHANNELS:
            raise ValueError(f"channel ต้องเป็นหนึ่งใน {CHANNELS}")

    def economy(self):
        """ภาวะเศรษฐกิจ ณ เวลาปัจจุบันของโลก (profile v3 ขึ้นไป) เป็นข้อมูลสาธารณะ เจ้าหน้าที่เห็นได้"""
        if self._economy is None:
            raise ValueError("config นี้ไม่มีภาวะเศรษฐกิจ ใช้ profile v3")
        return self._economy.public(self._now)

    def now(self):
        """เวลาปัจจุบันของโลก ใช้เทียบกับ known_at ของผลการผ่อน"""
        return self._now

    def random_fraud_plan(self):
        """สุ่มแผนตามสัดส่วนใน config สำหรับชุดทดสอบ"""
        plans = self.cfg["fraud"]["generator_plans"]
        plan = self._rng.choices(plans, [p["weight"] for p in plans])[0]
        return [{"type": t, "intensity": round(self._rng.uniform(0.2, 1), 2)} for t in plan["types"]]

    # ---------- API ที่ฝั่งเจ้าหน้าที่เรียกได้ ----------

    def verify(self, application_id, check_type, round_no=1):
        """ตรวจสอบ 1 อย่าง คืน verification record; ตรวจซ้ำได้ผลเดิม เว้นแต่ผลเดิม inconclusive"""
        if check_type not in self.cfg["checks"]:
            raise ValueError(f"ไม่รู้จัก check_type: {check_type}")
        rec = self._records[application_id]
        spec = self.cfg["checks"][check_type]
        rng = random.Random(f"{self.seed}-{application_id}-{check_type}-{round_no}")
        at = (datetime.fromisoformat(rec["app"]["submitted_at"])
              + timedelta(hours=(round_no - 1) * self.cfg["process"]["round_interval_hours"] + spec["hours"]))
        if check_type == "internal_duplicate_search":
            result, findings = self._search_duplicates(rec, at)
        elif check_type in rec["settled"]:
            result, findings = rec["settled"][check_type]
        elif rng.random() < spec["inconclusive"]:
            result, findings = "inconclusive", {}
        else:
            result, findings = getattr(self, "_check_" + check_type)(rec, spec, rng)
            if result != "inconclusive":
                rec["settled"][check_type] = (result, findings)
        return {"verification_id": f"VER-{rng.getrandbits(48):012x}", "application_id": application_id,
                "check_type": check_type, "round": round_no, "completed_at": at.isoformat(timespec="seconds"),
                "result": result, "findings": copy.deepcopy(findings), "cost_thb": spec["cost"]}

    def supply_documents(self, application_id, doc_types):
        """ผู้กู้ส่งเอกสารที่ขอเพิ่ม อาจส่งไม่ครบ คืนเฉพาะเอกสารที่ได้มา"""
        rec = self._records[application_id]
        w = self.cfg["world"]
        rate = w["fraud_supply_doc_rate"] if rec["truth"]["is_fraud"] else w["honest_supply_doc_rate"]
        docs = [self._document(t, rec["app"], rec["truth"], rec["hidden"]) for t in doc_types
                if self._rng.random() < rate and not (t == "salary_slip" and rec["hidden"]["no_slip"])]
        if "income_issuer_check" in self.cfg["checks"]:
            rec["hidden"].setdefault("supplied", []).extend(d["doc_type"] for d in docs)
        return docs

    def repay(self, application_id, loan=None):
        """ผลหลังอนุมัติ คืน (performance, hidden) (profile v3 ขึ้นไป)

        loan = เงื่อนไขอื่นจาก loan_terms (v6) ไม่ใส่ = ตามที่ขอ
        เรียกกับใบที่ถูกปฏิเสธได้ด้วย เพื่อรู้ว่าถ้าอนุมัติจะเป็นอย่างไร ห้ามส่ง hidden หรือผลของใบที่ถูกปฏิเสธให้เจ้าหน้าที่
        """
        if self._economy is None:
            raise ValueError("config นี้ไม่มีการผ่อนชำระ ใช้ profile v3")
        if loan is not None:
            self._need_offers()
        rec = self._records[application_id]
        return simulate(rec["app"], rec["truth"], rec["hidden"]["plan"], self._economy, self.cfg, self.seed, loan)

    def _need_offers(self):
        if "offers" not in self.cfg:
            raise ValueError("config นี้ไม่มีข้อเสนอวงเงินอื่น ใช้ profile v6")

    def respond_to_offer(self, application_id, loan):
        """ผู้กู้ตอบข้อเสนอ คืน "accept" หรือ "decline"

        แต่ละใบมีสัดส่วนต่ำสุดที่รับได้ค่าเดียว ข้อเสนอที่ดีกว่าจึงไม่ถูกปฏิเสธถ้าข้อเสนอที่แย่กว่าถูกรับ
        """
        self._need_offers()
        rec, o = self._records[application_id], self.cfg["offers"]
        split = loan.get("disbursement")
        worth = split["first_amount"] + o["second_part_weight"] * split["second_amount"] if split else loan["requested_amount"]
        plan = rec["hidden"]["plan"]
        mean = o["min_share"]["vehicle_ring" if "vehicle_ring" in plan else "fraud" if plan else "honest"]
        mean -= o["pressure_effect"] * rec["truth"]["true_financial_pressure"]
        floor = min(1, random.Random(f"{self.seed}-{application_id}-offer").gauss(mean, o["min_share_sd"]))
        return "accept" if worth >= floor * rec["app"]["loan"]["requested_amount"] else "decline"

    # ---------- checkpoint ----------

    def export_state(self):
        """คืน dict ที่ json.dumps ได้ มีเฉลยอยู่ข้างใน ห้ามวางไว้ฝั่งเจ้าหน้าที่"""
        return copy.deepcopy({"state_version": STATE_VERSION, "seed": self.seed, "rng": self._rng.getstate(),
                              "now": self._now.isoformat(), "ring": self._ring, "crooked": self._crooked,
                              "records": list(self._records.values())})

    def import_state(self, state):
        """กลับไปยังจุดที่ export ไว้ ต้องใช้ config และ seed เดียวกัน"""
        if state["state_version"] != STATE_VERSION:
            raise ValueError(f"state_version ไม่ตรง: {state['state_version']} (ต้องเป็น {STATE_VERSION})")
        if state["seed"] != self.seed:
            raise ValueError(f"seed ไม่ตรง: state ใช้ {state['seed']} แต่ sim ใช้ {self.seed}")
        if (state.get("crooked") is not None) != self._v2:
            raise ValueError("state มาจากโลกคนละ profile")
        state = copy.deepcopy(state)
        self._crooked = state.get("crooked")
        version, internal, gauss_next = state["rng"]
        self._rng.setstate((version, tuple(internal), gauss_next))
        self._now = datetime.fromisoformat(state["now"])
        self._ring = state["ring"]
        self._records = OrderedDict((rec["app"]["application_id"], rec) for rec in state["records"])
        self._index = {}
        for rec in state["records"]:
            self._add_to_index(rec["app"])

    # ---------- สร้างใบสมัคร ----------

    def _hex(self, prefix, digits=12):
        return prefix + format(self._rng.getrandbits(digits * 4), f"0{digits}x")

    def _syn_id(self):
        return f"SYN-{self._rng.randrange(10**10):010d}"

    @staticmethod
    def _business_time(t):
        """เวลาที่เกิน 16:30 เลื่อนส่วนเกินไปต่อที่ 08:30 ของวันทำการถัดไป (จันทร์-เสาร์)"""
        opening = t.replace(hour=8, minute=30, second=0, microsecond=0)
        if t < opening:   # กลางดึกถึงเช้า กระจายไปในสองชั่วโมงแรก
            t = opening + (t - t.replace(hour=0, minute=0, second=0, microsecond=0)) * (2 / 8.5)
        close = t.replace(hour=16, minute=30, second=0, microsecond=0)
        if t > close:
            t = close + timedelta(hours=16) + (t - close)
        return t + timedelta(days=1) if t.weekday() == 6 else t

    def _tick(self):
        gap = self._rng.expovariate(1 / self.cfg["world"]["mean_minutes_between_applications"])
        if self._economy:
            gap /= 1 + self.cfg["economy"]["demand_growth"] * self._economy.at(self._now)["recession"]
        self._now = self._business_time(self._now + timedelta(minutes=gap))
        return self._now

    def _small_employer(self):
        n = self.cfg["world"]["employers"]
        return f"บริษัทจำลอง {self._rng.randrange(n // 10, n):03d}"

    def _employer(self, colluding):
        if not self._v2:
            return f"บริษัทจำลอง {self._rng.randrange(500):03d}"
        if not colluding:
            rank = self._rng.choices(range(len(self._employer_cum)), cum_weights=self._employer_cum)[0]
            return f"บริษัทจำลอง {rank:03d}"
        entry = self._rng.choice(self._crooked["employers"])
        name = entry[0]
        entry[1] += 1
        if entry[1] >= self.cfg["fraud"]["colluding_employer_uses"]:
            entry[:] = [self._small_employer(), 0]
        return name

    def _appraiser(self, branch_id, colluding):
        """คืน (appraiser_id, ตัวคูณความหละหลวมประจำตัว)"""
        if not self._v2:
            return f"APR-{branch_id}-{self._rng.randint(1, 2)}", 1
        per_branch = self.cfg["world"]["appraisers_per_branch"]
        number = self._rng.randint(1, per_branch)
        if colluding:
            entry = self._crooked["appraisers"][branch_id]
            number = entry[0]
            entry[1] += 1
            if entry[1] >= self.cfg["fraud"]["colluding_appraiser_uses"]:
                entry[:] = [self._rng.randint(1, per_branch), 0]
        name = f"APR-{branch_id}-{number}"
        return name, math.exp(random.Random(f"{self.seed}-{name}").gauss(0, self.cfg["world"]["appraiser_bias_sd"]))

    # ---------- ที่มาของหลักประกันและขบวนการจัดหารถ (v5) ----------

    def _referrer(self, small=False):
        n = len(self._referrer_cum)
        rank = self._rng.randrange(n // 10, n) if small else self._rng.choices(range(n), cum_weights=self._referrer_cum)[0]
        kinds = ("dealer", "agent", "customer")
        return {"type": kinds[rank % 3], "referrer_id": f"REF-{rank:03d}"}

    def _new_ring(self):
        """ผู้แนะนำของขบวนการเป็นผู้แนะนำรายเล็กที่มีลูกค้าสุจริตด้วย จึงใช้ชื่อตัดสินไม่ได้"""
        return {"ring_id": self._hex("RING-", 6), "uses": 0, "referrer": self._referrer(small=True), "vehicles": [],
                "contacts": [[self._hex("ph-", 8), self._hex("ad-", 8)] for _ in range(self.cfg["fraud"]["ring_handlers"])]}

    def _use_ring(self):
        entry = self._rng.choice(self._crooked["rings"])
        entry["uses"] += 1
        if entry["uses"] >= self.cfg["fraud"]["vehicle_ring_uses"]:
            self._crooked["rings"][self._crooked["rings"].index(entry)] = self._new_ring()
        return entry

    def _seen_vehicle(self, ctype):
        """รถมือสองที่เจ้าของเดิมเคยยื่นไว้โดยสุจริต แล้วขายให้ผู้กู้รายนี้"""
        for old in islice(reversed(self._records.values()), self.cfg["world"]["returning_lookback"]):
            if old["app"]["collateral"]["type"] == ctype and not old["truth"]["is_fraud"]:
                return self._vehicle_card(old["app"]["collateral"], old["hidden"])
        return None

    @staticmethod
    def _vehicle_card(col, hidden):
        return {**{k: copy.deepcopy(col[k]) for k in ("collateral_id", "registration_no", "province", "type", "attributes")},
                "base": hidden["base"], "quality": hidden["quality"]}

    def _holding(self, ctype, attributes, year, ring, true_owner, bought_seen):
        """คืน (สิ่งที่แจ้ง, สถานะโอน, จำนวนวันตั้งแต่โอนในทะเบียน)"""
        rng, h = self._rng, self.cfg["world"]["holding"]
        vehicle = ctype in VEHICLE_TYPES
        oldest = max(1, (year - attributes["year"]) * 12) if vehicle else 480
        if ring is not None:
            source = rng.choices(("dealer", "private", "family"), h["ring_source"])[0]
            months = rng.randint(4, 8) if rng.random() < h["ring_aged"] * ring else rng.randint(0, 3)
            unfiled = h["ring_unfiled"] * (1 - ring)
            status = rng.choices(("none", "pending", "registered"), (unfiled, h["ring_pending"], 1 - unfiled - h["ring_pending"]))[0]
            if months > 3:
                status = "registered"
        else:
            source = rng.choices(("new", "dealer", "private", "family"), h["vehicle_source" if vehicle else "property_source"])[0]
            months = round(rng.lognormvariate(math.log(h["median_months"]["vehicle" if vehicle else "property"]), 1.0))
            recent = vehicle and (bought_seen or rng.random() < h["recent_purchase_rate"])
            if recent:
                months, source = rng.randint(0, 3), source if source != "new" else "dealer"
            elif source == "new" and vehicle:
                months = oldest
            status = "pending" if recent and months <= 1 and rng.random() < h["pending_rate"] else "registered"
            if not true_owner:
                status = "none"
        months = min(months, oldest)
        days = months * 30 + rng.randint(1, 29)
        if status == "none":       # ทะเบียนยังเป็นชื่อเจ้าของจริงที่ถือมานาน
            days = rng.randint(200, 200 + oldest * 30)
        elif ring is None and rng.random() < h["late_registration_rate"]:   # ซื้อนานแล้วแต่เพิ่งไปโอน
            days = round(days * rng.uniform(0.05, 0.6)) + 1
        if ring is not None and rng.random() < h["ring_false_story"] * (1 - ring):
            months = min(oldest, months + rng.randint(6, 36))
        return {"months_held": months, "acquired_from": source}, status, days

    def _returning_customer(self):
        """ลูกค้าสุจริตรายเดิม บางส่วนยื่นหลักประกันชิ้นเดิมอีกครั้ง (v2)"""
        w = self.cfg["world"]
        back = self._rng.randrange(min(w["returning_lookback"], len(self._records)))
        old = self._records[next(islice(reversed(self._records), back, None))]
        if old["truth"]["is_fraud"]:
            return None
        return self._reuse(old, same_collateral=self._rng.random() < w["resubmit_share"])

    @staticmethod
    def _reuse(rec, same_collateral, case_id=None, at=None):
        """คนเดิม (และหลักประกันเดิมถ้าระบุ) สำหรับใบสมัครใบต่อไป"""
        return {"applicant": copy.deepcopy(rec["app"]["applicant"]), "truth": rec["truth"], "hidden": rec["hidden"],
                "collateral": copy.deepcopy(rec["app"]["collateral"]) if same_collateral else None,
                "case_id": case_id, "at": at}

    def _build(self, manipulations, source, strategy_id, ctype, branch_id, tactics=None, reuse=None):
        rng, w, f = self._rng, self.cfg["world"], self.cfg["fraud"]
        plan = {m["type"]: m["intensity"] for m in manipulations}
        tactics = tactics or {}
        now = reuse["at"] if reuse else self._tick()   # reuse ที่ส่งเข้ามา = ใบต่อไปของแผนเดียวกัน
        follow_up = reuse is not None
        branches = w["branches"]
        branch_id = branch_id or rng.choice(list(branches))
        rural = branches[branch_id]["rural"]
        if ctype is None and "vehicle_ring" in plan:
            ctype = rng.choices(VEHICLE_TYPES, [w["collateral"][t]["weight"] * (rural if t == "farm_vehicle" else 1) for t in VEHICLE_TYPES])[0]
        elif ctype is None:
            weights = [w["collateral"][t]["weight"] * (rural if t == "farm_vehicle" else 1) for t in COLLATERAL_TYPES]
            ctype = rng.choices(COLLATERAL_TYPES, weights)[0]
        elif ctype not in COLLATERAL_TYPES:
            raise ValueError(f"ไม่รู้จัก collateral type: {ctype}")

        if self._v2 and not plan and self._records and rng.random() < w["returning_customer_rate"]:
            reuse = self._returning_customer()
        if reuse and reuse["collateral"]:
            ctype = reuse["collateral"]["type"]

        # ข้อเท็จจริงของผู้กู้
        occupation = self._occupation(ctype, rural)
        spec = w["occupations"][occupation]
        income = max(7000, spec["income"] * math.exp(rng.gauss(0, spec["sigma"])))
        if ctype == "truck_10w":
            income *= 2.2
        debt = income * rng.betavariate(1.2, 6) if rng.random() < 0.65 else 0
        overdue = rng.choices([0, 30, 60, 120], [90, 6, 2.5, 1.5])[0]
        national_id, name = self._syn_id(), f"ผู้กู้จำลอง {rng.randrange(10**6):06d}"
        age = min(68, max(20, round(rng.gauss(42, 11))))
        phone, address = self._hex("ph-", 8), self._hex("ad-", 8)
        applicant_id = self._hex("PER-")
        if not self._v2 and not plan and self._records and rng.random() < w["returning_customer_rate"]:
            old = self._records[next(reversed(self._records))]
            if not old["truth"]["is_fraud"]:   # ลูกค้าเดิมกลับมาพร้อมหลักประกันชิ้นใหม่
                prev = old["app"]["applicant"]
                national_id, name, age = prev["national_id"], prev["full_name"], prev["age"]
                phone, address, applicant_id = prev["phone_hash"], prev["address_hash"], prev["applicant_id"]
                income, debt, occupation = old["truth"]["true_monthly_income"], old["truth"]["true_monthly_debt"], old["truth"]["true_occupation"]
                overdue = old["hidden"]["overdue"]
        if "debt_concealment" in plan:
            debt = max(debt, income * f["concealed_debt_income_ratio"] * rng.uniform(0.6, 1.2))
        if "occupation_fabrication" in plan or "employer_collusion" in plan:
            occupation = rng.choice(["daily_wage", "freelance"])
        if "nominee_borrower" in plan and not tactics.get("avoid_ring") and rng.random() < plan["nominee_borrower"]:
            phone, address = rng.choice(self._ring)

        ring = seen = None
        alone = bool(tactics.get("avoid_ring"))
        if self._v5:
            referral = self._referrer() if rng.random() < w["referral_rate"] else {"type": "none", "referrer_id": None}
            if "vehicle_ring" in plan and not (reuse and reuse["collateral"]):
                ring, r = self._use_ring(), plan["vehicle_ring"]
                if not alone:   # ยิ่งเตรียมมาดี ยิ่งใช้คนและรถชุดเดิมซ้ำ
                    if rng.random() < f["ring_contact_use"][0] + f["ring_contact_use"][1] * r:
                        phone, address = rng.choice(ring["contacts"])
                    if rng.random() < f["ring_referrer_use"][0] + f["ring_referrer_use"][1] * r:
                        referral = ring["referrer"]
                    cars = [v for v in ring["vehicles"] if v["type"] == ctype]
                    if cars and rng.random() < f["ring_vehicle_reuse"] * r:
                        seen = copy.deepcopy(rng.choice(cars))
            elif not plan and not reuse:
                if self._records and rng.random() < w["family_contact_rate"]:   # คนในบ้านใช้เบอร์เดียวกัน
                    back = rng.randrange(min(w["returning_lookback"], len(self._records)))
                    kin = self._records[next(islice(reversed(self._records), back, None))]
                    if not kin["truth"]["is_fraud"]:
                        phone, address = kin["app"]["applicant"]["phone_hash"], kin["app"]["applicant"]["address_hash"]
                if ctype in VEHICLE_TYPES and rng.random() < w["resold_vehicle_rate"]:
                    seen = self._seen_vehicle(ctype)

        eco = home = None
        if self._economy:
            eco = self._economy.at(now)
            if not reuse:
                home = self._economy.household(rng, occupation, income, debt, eco)
                income, debt = home["income"], home["debt"]
                m = self.cfg["economy"]["overdue_multiplier"]
                late = m["base"] + m["pressure"] * home["pressure"]
                overdue = rng.choices([0, 30, 60, 120], [90, 6 * late, 2.5 * late, 1.5 * late])[0]

        # สิ่งที่แจ้งในใบสมัคร
        inflation = max([0] + [f[t + "_max"] * plan[t] for t in ("income_inflation", "employer_collusion", "staged_income") if t in plan])
        declared_income = income * rng.gauss(1.02, 0.05) * (1 + inflation)
        hiding = self.cfg["economy"]["debt_hiding"] * home["pressure"] if home else 0
        declared_debt = debt * rng.uniform(0.85 - hiding, 1.0) * (1 - plan.get("debt_concealment", 0))
        declared_occupation = "salaried" if "occupation_fabrication" in plan or "employer_collusion" in plan else occupation
        if reuse:   # คนเดิม ข้อเท็จจริงและสิ่งที่แจ้งต้องเหมือนใบก่อน
            t, a = reuse["truth"], reuse["applicant"]
            income, debt, occupation = t["true_monthly_income"], t["true_monthly_debt"], t["true_occupation"]
            overdue, national_id, declared_occupation = reuse["hidden"]["overdue"], a["national_id"], a["occupation"]
            declared_income, declared_debt = a["declared_monthly_income"], a["declared_monthly_debt"]

        # หลักประกัน
        attributes, base = self._collateral(ctype, branches[branch_id]["price"], now.year)
        if eco:
            base *= self._economy.collateral_factor(ctype in VEHICLE_TYPES, eco)
        quality = math.exp(rng.gauss(0, 0.05))
        same = reuse["collateral"] if reuse else None
        if same:
            attributes, base, quality = same["attributes"], reuse["hidden"]["base"], reuse["hidden"]["quality"]
        elif seen:
            attributes, base, quality = seen["attributes"], seen["base"], seen["quality"]
        colluding = "appraiser_collusion" in plan
        inflate = 1 + (f["appraiser_collusion_max"] * plan["appraiser_collusion"] if colluding else 0)
        true_value = base * quality * (1 - f["hidden_damage_max"] * plan.get("condition_misrepresentation", 0))
        appraised = base * quality * rng.gauss(1, 0.04) * (1 + f["overvaluation_max"] * plan.get("collateral_overvaluation", 0))
        reference = base * rng.gauss(1, 0.04) * inflate
        if self._v2:
            appraiser_id, bias = self._appraiser(branch_id, colluding)
            appraised *= bias * inflate
        true_owner, true_lien = True, False
        if "ownership_fraud" in plan:
            true_owner, true_lien = rng.choice([(False, False), (True, True), (False, True)])
        if same:
            true_owner, true_lien = reuse["truth"]["true_owner"], reuse["truth"]["true_lien"]
        elif ring:
            true_owner = False
        if self._v5:
            if same:
                holding = same["holding"]
                status, moved, ring_id = (reuse["hidden"][k] for k in ("transfer_status", "transfer_days", "ring_id"))
            else:
                holding, status, moved = self._holding(ctype, attributes, now.year, plan["vehicle_ring"] if ring else None,
                                                       true_owner, bool(seen))
                ring_id = ring["ring_id"] if ring else None

        # เงื่อนไขกู้ ระยะผ่อนสุ่มแบบเดียวกันทุกคน คนทุจริตขอวงเงินสูงกว่าเล็กน้อย (ค่าเดา)
        pol = self.cfg["policy"]
        term_max = pol["term_max"][ctype]
        terms = [t for t in (12, 18, 24, 36, 48, 60, 80, 120) if t <= term_max]
        term = rng.choice(terms)
        rate = round(rng.uniform(*w["rate_offered"]["vehicle" if ctype in VEHICLE_TYPES else "property"]), 4)
        if "ask_level" in tactics:
            amount = appraised * pol["ltv_max"][ctype] * (0.40 + 0.60 * tactics["ask_level"]) * rng.uniform(0.96, 1.0)
            capacity = (0.20 + 0.36 * tactics["ask_level"]) * declared_income - declared_debt * 0.5
        elif plan:
            # ค่าต่าง ๆ ต้องซ้อนทับกับคนสุจริต ไม่ให้ officer จับได้จากรอยของตัวสร้างข้อมูล
            amount = appraised * pol["ltv_max"][ctype] * rng.uniform(0.60, 1.03)
            capacity = rng.uniform(0.25, 0.56) * declared_income - declared_debt * 0.5
        else:
            strain = self.cfg["economy"]["strained_ask"] * (home["pressure"] if home else reuse["truth"]["true_financial_pressure"]) if eco else 0
            amount = appraised * pol["ltv_max"][ctype] * rng.uniform(0.40 + strain, 1.06)
            capacity = rng.uniform(0.15, 0.58) * declared_income - declared_debt * 0.5
        amount = min(amount, pol["amount_max"][ctype], max(1000, capacity) / installment(1, rate, term))
        amount = max(5000, round(amount / 1000) * 1000)

        app = {
            "schema_version": self.cfg["schema_version"], "application_id": self._hex("APP-"),
            "submitted_at": now.isoformat(timespec="seconds"), "branch_id": branch_id,
            "officer_id": f"OFF-{branch_id}-{rng.randint(1, 3)}", "channel": rng.choice(["branch", "branch", "online"]),
            "applicant": {
                "applicant_id": applicant_id, "national_id": national_id, "full_name": name, "age": age,
                "province": branches[branch_id]["province"], "occupation": declared_occupation,
                "employer_name": self._employer("employer_collusion" in plan) if declared_occupation in ("salaried", "government") else None,
                "months_in_job": max(1, round(rng.lognormvariate(3.7, 0.9))),
                "declared_monthly_income": round(declared_income / 100) * 100,
                "declared_monthly_debt": round(declared_debt / 100) * 100,
                "phone_hash": phone, "address_hash": address,
            },
            "collateral": {
                "collateral_id": self._hex("COL-"), "type": ctype, "registration_no": f"SYN-REG-{rng.randrange(10**8):08d}",
                "province": branches[branch_id]["province"], "declared_owner_national_id": national_id,
                "declared_lien": False, "attributes": attributes,
                "appraisal": {"appraised_value": round(appraised / 1000) * 1000,
                              "reference_value": round(reference / 1000) * 1000,
                              "appraiser_id": appraiser_id if self._v2 else self._appraiser(branch_id, False)[0], "method": "branch",
                              "appraised_at": (now - timedelta(minutes=40)).isoformat(timespec="seconds")},
            },
            "loan": {
                "purpose": rng.choice(["working_capital", "household", "education", "medical", "refinance", "farming"]),
                "requested_amount": amount, "term_months": term, "annual_rate": rate,
                "upfront_fees": round(amount * rng.uniform(*w["upfront_fee_rate"])),
                "monthly_installment": round(installment(amount, rate, term)),
            },
            "documents": [],
        }
        if home:
            app["applicant"]["household_size"] = home["size"]
            app["applicant"]["declared_monthly_expenses"] = round(home["expenses"] * rng.uniform(0.75, 1.0) / 100) * 100
            settled = 3.7 if "strategic_default" in plan else 4.3 - 0.5 * home["pressure"]
            app["applicant"]["months_at_address"] = max(1, round(rng.lognormvariate(settled, 0.9)))
            if home["shock"]:
                app["applicant"]["months_in_job"] = rng.randint(1, 18)
        if eco:
            app["economy"] = self._economy.public(now)
        if "staged_income" in plan and not reuse:   # ประวัติที่เพิ่งสร้าง อายุงานจึงมักสั้น แต่ไม่ต่ำกว่าเกณฑ์
            app["applicant"]["months_in_job"] = self.cfg["policy"]["job_months_min"] + round(rng.lognormvariate(2.0, 0.8))
        if "channel" in tactics:
            app["channel"] = tactics["channel"]
        if reuse:
            app["applicant"] = reuse["applicant"]
        if same:
            for key in ("collateral_id", "registration_no", "province"):
                app["collateral"][key] = same[key]
        elif seen:
            for key in ("collateral_id", "registration_no", "province"):
                app["collateral"][key] = seen[key]
        if self._v5:
            app["referral"] = dict(referral)
            app["collateral"]["holding"] = dict(holding)
        forged = plan.get("document_forgery")
        hidden = {"plan": plan, "overdue": overdue, "other_id": self._syn_id(),
                  "forgery": forged}
        if self._v2:
            hidden.update(base=base, quality=quality, avoid_ring=bool(tactics.get("avoid_ring")))
            if same:
                hidden["other_id"] = reuse["hidden"]["other_id"]
        if self._v5:
            hidden.update(transfer_status=status, transfer_days=moved, ring_id=ring_id)
            if ring:
                car = self._vehicle_card(app["collateral"], hidden)
                ring["vehicles"] = [v for v in ring["vehicles"] if v["collateral_id"] != car["collateral_id"]][-4:] + [car]
        truth = {
            "application_id": app["application_id"], "case_id": self._hex("CASE-"), "is_fraud": bool(plan),
            "fraud_types": list(plan), "manipulations": copy.deepcopy(manipulations),
            "source": source, "strategy_id": strategy_id,
            "true_monthly_income": round(income), "true_occupation": occupation, "true_monthly_debt": round(debt),
            "true_collateral_value": round(true_value), "true_owner": true_owner, "true_lien": true_lien,
        }
        if self._v2:
            truth["tactics"] = copy.deepcopy(tactics)
            if reuse and reuse["case_id"]:
                truth["case_id"] = reuse["case_id"]
        if home:
            truth.update(true_monthly_expenses=round(home["expenses"]), true_household_aid=round(home["aid"]),
                         true_income_shock=home["shock"], true_financial_pressure=round(home["pressure"], 3))
        elif eco:
            truth.update({k: reuse["truth"][k] for k in ("true_monthly_expenses", "true_household_aid",
                                                         "true_income_shock", "true_financial_pressure")})
        if self._v5:
            truth.update(true_ring_id=ring_id, true_transfer_status=status)
        # เอกสารที่หามาได้ขึ้นกับอาชีพจริง ถ้าไม่ปลอมเอกสารก็ไม่มีสลิปของอาชีพที่แต่งขึ้น
        missing = set()
        if declared_occupation != occupation and forged is None and "employer_collusion" not in plan:
            missing.add("salary_slip")
        elif rng.random() < w["honest_missing_doc_rate"]:
            missing.add(rng.choice(["house_registration", "bank_statement", "collateral_photo", "income_certificate"]))
        exact = w.get("forgery_names_documents") and forged is not None
        if exact:   # แผนที่ปลอมเอกสารต้องมีเอกสารนั้นยื่นมาด้วย
            hidden["altered"] = []
            missing -= set(INCOME_DOCS)
        hidden["no_slip"] = "salary_slip" in missing   # ขอเพิ่มทีหลังก็ยังหาไม่ได้
        first = {"app": app, "truth": truth, "hidden": hidden, "settled": {}}
        app["documents"] = [self._document(t, app, truth, hidden) for t in required_documents(app) if t not in missing]
        if exact and not hidden["altered"] and "identity_misuse" not in plan:
            for i, d in enumerate(app["documents"]):   # สุ่มแล้วไม่ถูกปลอมเลย จึงปลอมฉบับแรกที่เกี่ยวข้อง
                again = self._document(d["doc_type"], app, truth, hidden, force=True)
                if hidden["altered"]:
                    app["documents"][i] = again
                    break
        if exact:
            truth["true_altered_documents"] = copy.deepcopy(hidden["altered"])

        recs = [first]
        if "double_pledge" in plan and not self._v2:
            others = [b for b in branches if b != branch_id]
            for b in rng.sample(others, 1 + round(2 * plan["double_pledge"])):
                app2, truth2 = copy.deepcopy(app), copy.deepcopy(truth)
                app2["application_id"] = truth2["application_id"] = self._hex("APP-")
                app2["branch_id"], app2["officer_id"] = b, f"OFF-{b}-{rng.randint(1, 3)}"
                app2["applicant"]["applicant_id"], app2["collateral"]["collateral_id"] = self._hex("PER-"), self._hex("COL-")
                app2["submitted_at"] = self._business_time(now + timedelta(minutes=rng.uniform(5, 240))).isoformat(timespec="seconds")
                app2["collateral"]["appraisal"]["appraiser_id"] = f"APR-{b}-{rng.randint(1, 2)}"
                for d in app2["documents"]:
                    d["document_id"] = self._hex("DOC-")
                recs.append({"app": app2, "truth": truth2, "hidden": hidden, "settled": {}})
        for r in recs:
            self._store(r)
        apps, truths = [copy.deepcopy(r["app"]) for r in recs], [copy.deepcopy(r["truth"]) for r in recs]
        if self._v2 and not follow_up:
            others = rng.sample([b for b in branches if b != branch_id], len(branches) - 1)
            at = now
            for kind in ("double_pledge", "loan_stacking"):
                for _ in range(1 + round(2 * plan[kind]) if kind in plan else 0):
                    share = w.get("same_branch_share", 0)
                    if share and rng.random() < share:
                        target = branch_id
                    elif others:
                        target = others.pop()
                    else:
                        break
                    if "pledge_gap_hours" in tactics:
                        at = self._business_time(at + timedelta(hours=tactics["pledge_gap_hours"], minutes=rng.uniform(5, 60)))
                    else:
                        at = self._business_time(now + timedelta(minutes=rng.uniform(5, 240)))
                    more = self._build(manipulations, source, strategy_id, None, target, tactics,
                                       self._reuse(first, kind == "double_pledge", truth["case_id"], at))
                    apps += more[0]
                    truths += more[1]
        return apps, truths

    def _occupation(self, ctype, rural):
        occ = self.cfg["world"]["occupations"]
        boost = {"truck_10w": {"driver": 6, "business_owner": 5, "government": 0.1, "daily_wage": 0, "salaried": 0.3},
                 "farm_vehicle": {"farmer": 8}, "land": {"farmer": 2}}.get(ctype, {})
        weights = [occ[o]["weight"] * boost.get(o, 1) * (rural if o == "farmer" else 1) for o in occ]
        return self._rng.choices(list(occ), weights)[0]

    def _collateral(self, ctype, price, year):
        rng, spec = self._rng, self.cfg["world"]["collateral"][ctype]
        condition = rng.choices(["good", "fair", "poor"], [60, 33, 7])[0]
        factor = {"good": 1.0, "fair": 0.88, "poor": 0.70}[condition]
        if ctype in VEHICLE_TYPES:
            age = rng.randint(1, spec["max_age"])
            use = round(age * spec["use_per_year"] * rng.uniform(0.6, 1.4), -2 if ctype != "farm_vehicle" else -1)
            key = "engine_hours" if ctype == "farm_vehicle" else "mileage_km"
            value = rng.uniform(*spec["new_price"]) * (1 - spec["dep"]) ** age * factor
            return {"year": year - age, key: int(use), "condition": condition}, max(8000, value)
        area = round(math.exp(rng.uniform(math.log(spec["area"][0]), math.log(spec["area"][1]))))
        per = rng.uniform(*spec["price_per_sqwah"]) * price
        deed = rng.choice(["chanote", "chanote", "nor_sor_3_gor"])
        if ctype == "land":
            road = rng.random() < 0.85
            return {"area_sqwah": area, "title_deed_type": deed, "road_access": road}, area * per * (1 if road else 0.6)
        sqm, age = round(rng.uniform(60, 220)), rng.randint(0, 35)
        value = area * per + sqm * rng.uniform(*spec["build_per_sqm"]) * max(0.3, 1 - 0.02 * age) * factor
        return {"area_sqwah": area, "usable_area_sqm": sqm, "building_age": age, "condition": condition,
                "title_deed_type": "chanote"}, value

    def _document(self, doc_type, app, truth, hidden, force=False):
        rng, person, forgery = self._rng, app["applicant"], hidden["forgery"]
        forged = forgery is not None and (force or rng.random() < 0.4 + 0.6 * forgery)
        # ชื่อในเอกสารสิทธิ์ไม่ใช่ผู้กู้ทั้งที่ไม่มีการโอน (v5 แยกกรณีโอนชื่อไว้ก่อนหรือรอโอน)
        status = hidden.get("transfer_status")
        not_theirs = not truth["true_owner"] if status is None else status == "none"
        relevant = False   # เอกสารนี้ต้องแก้จึงจะตรงกับที่แจ้งหรือไม่
        fields, issuer, holder = {}, "หน่วยงานจำลอง", person["national_id"]
        method = None      # ประเภทการปลอม ใช้บันทึกในเฉลยเท่านั้น
        if doc_type in INCOME_DOCS:
            plan = hidden["plan"]
            relevant = (("income_inflation" in plan or "occupation_fabrication" in plan)
                        and "staged_income" not in plan and "employer_collusion" not in plan)
            real = person["declared_monthly_income"] if forged or not relevant else truth["true_monthly_income"]
            fields["monthly_income"] = round(real * rng.gauss(1, 0.08 if doc_type == "bank_statement" else 0.02))
            issuer = person["employer_name"] if doc_type == "salary_slip" else "ผู้ออกเอกสารจำลอง"
        elif doc_type in ("vehicle_registration", "title_deed"):
            relevant = not_theirs
            method = "owner_altered"
            fields = {"registration_no": app["collateral"]["registration_no"],
                      "owner_national_id": hidden["other_id"] if (relevant and not forged) or status == "pending" else person["national_id"]}
        elif doc_type == "national_id_card":
            relevant = "identity_misuse" in hidden["plan"]
        if self.cfg["world"].get("forgery_names_documents"):
            # แต่ละแผนต้องมีเอกสารเป้าหมาย: ภาระผูกพัน = เอกสารสิทธิ์, ไม่มีเป้าหมายอื่น = เอกสารรายได้
            if doc_type in ("vehicle_registration", "title_deed") and forged and not relevant and truth["true_lien"]:
                relevant, method = True, "lien_hidden"
            elif doc_type in INCOME_DOCS:
                plan = hidden["plan"]
                other_target = truth["true_lien"] or not_theirs or "identity_misuse" in plan
                method = "figures_altered" if "income_inflation" in plan and relevant else "content_fabricated"
                if doc_type == "salary_slip" and relevant and "occupation_fabrication" in plan:
                    method = "issuer_did_not_issue"
                if forged and not relevant and not other_target:
                    relevant = True
        elif (forged and doc_type in INCOME_DOCS and set(hidden["plan"]) == {"document_forgery"}
                and self.cfg["world"].get("forgery_always_traces")):
            relevant = True   # ตัวเลขตรงความจริง แต่ตัวเอกสารถูกทำขึ้น
        mean = 0.25 + 0.4 * (forgery or 0) if relevant and (forged or doc_type == "national_id_card") else 0.17
        issued = datetime.fromisoformat(app["submitted_at"]) - timedelta(days=rng.randint(1, 30))
        document_id = self._hex("DOC-")
        if relevant and forged and method and "altered" in hidden:
            hidden["altered"].append({"document_id": document_id, "doc_type": doc_type, "method": method})
        return {"document_id": document_id, "doc_type": doc_type, "issuer": issuer,
                "issued_date": issued.date().isoformat(), "holder_national_id": holder, "fields": fields,
                "scan": {"tamper_score": round(rng.betavariate(12 * mean, 12 * (1 - mean)), 3),
                         "legibility": round(rng.betavariate(18, 2), 3)}}

    # ---------- ทะเบียนใบสมัครภายใน ----------

    @staticmethod
    def _keys(app):
        a = app["applicant"]
        return (("collateral", app["collateral"]["registration_no"]), ("person", a["national_id"]),
                ("contact", a["phone_hash"]))

    def _add_to_index(self, app):
        for key in self._keys(app):
            self._index.setdefault(key, []).append(app["application_id"])

    def _store(self, rec):
        app = rec["app"]
        self._records[app["application_id"]] = rec
        self._add_to_index(app)
        while len(self._records) > self.cfg["world"]["retention"]:
            old_id, old = self._records.popitem(last=False)
            for key in self._keys(old["app"]):
                ids = self._index[key]
                ids.remove(old_id)
                if not ids:
                    del self._index[key]

    # ---------- การตรวจสอบ ----------

    def _search_duplicates(self, rec, at):
        app, lag = rec["app"], timedelta(hours=self.cfg["process"]["branch_sync_lag_hours"])
        matched = {}
        for kind, value in self._keys(app):
            found = 0
            for other_id in reversed(self._index[(kind, value)]):   # ใบใหม่สุดก่อน จำกัดจำนวนต่อชนิด
                if found == self.cfg["process"]["duplicate_match_limit"]:
                    break
                if other_id == app["application_id"]:
                    continue
                other = self._records[other_id]["app"]
                delay = timedelta(0) if other["branch_id"] == app["branch_id"] else lag
                if datetime.fromisoformat(other["submitted_at"]) + delay <= at:
                    matched.setdefault(other_id, []).append(kind)
                    found += 1
        return ("fail" if matched else "pass"), {"matches": list(matched), "matched_on": matched}

    @staticmethod
    def _noisy(problem, spec, rng):
        """True เมื่อผลตรวจบอกว่ามีปัญหา"""
        return rng.random() < (spec["sens"] if problem else spec["false_fail"])

    def _check_credit_bureau(self, rec, spec, rng):
        truth = rec["truth"]
        if "identity_misuse" in truth["fraud_types"]:   # เห็นประวัติของเจ้าของตัวตน
            debt, overdue = rec["app"]["applicant"]["declared_monthly_debt"], 0
        else:
            debt = truth["true_monthly_debt"] if rng.random() < spec["coverage"] else truth["true_monthly_debt"] * rng.uniform(0, 0.6)
            overdue = rec["hidden"]["overdue"]
        bad = overdue > self.cfg["policy"]["overdue_days_max"]
        findings = {"monthly_debt": round(debt), "worst_overdue_days": overdue}
        if self._economy:
            q, plan = self.cfg["fraud"]["inquiries"], rec["hidden"]["plan"]
            mean = q["base"] + q["pressure"] * truth["true_financial_pressure"] + sum(q.get(k, 0) * (0.5 + 0.5 * v) for k, v in plan.items())
            findings["recent_inquiries"] = sum(rng.random() < mean / 10 for _ in range(10))
        return ("fail" if bad else "pass"), findings

    def _check_registry_lookup(self, rec, spec, rng):
        t, status = rec["truth"], rec["hidden"].get("transfer_status")
        not_theirs = not t["true_owner"] if status is None else status == "none"
        other_owner, lien = self._noisy(not_theirs, spec, rng), self._noisy(t["true_lien"], spec, rng)
        if status:
            pending = status == "pending"   # แจ้งโอนแล้วแต่ทะเบียนยังไม่อัปเดต ยังบอกไม่ได้ว่าใครเป็นเจ้าของ
            return ("fail" if lien or (other_owner and not pending) else "pass"), {
                "owner_matches": None if pending else not other_owner, "lien_found": lien,
                "last_transfer_days": None if pending else rec["hidden"]["transfer_days"]}
        return ("fail" if other_owner or lien else "pass"), {"owner_matches": not other_owner, "lien_found": lien}

    def _check_identity_check(self, rec, spec, rng):
        bad = self._noisy("identity_misuse" in rec["truth"]["fraud_types"], spec, rng)
        return ("fail" if bad else "pass"), {"identity_matches": not bad}

    def _check_employer_callback(self, rec, spec, rng):
        types = rec["truth"]["fraud_types"]
        fake_job = "occupation_fabrication" in types and "employer_collusion" not in types   # นายจ้างที่ร่วมมือจะยืนยันให้
        bad = self._noisy(fake_job or "identity_misuse" in types, spec, rng)
        return ("fail" if bad else "pass"), {"employed": not bad}

    def _check_income_crosscheck(self, rec, spec, rng):
        declared, true = rec["app"]["applicant"]["declared_monthly_income"], rec["truth"]["true_monthly_income"]
        tol = 1 - self.cfg["signals"]["income_mismatch_max"]
        limits = self.cfg["fraud"].get("crosscheck_sens", {})
        sens = min([spec["sens"]] + [limits[t] for t in rec["truth"]["fraud_types"] if t in limits])
        bad = self._noisy(true < declared * tol, {**spec, "sens": sens}, rng)
        if bad:
            estimate = min(true, declared * tol) * rng.uniform(0.92, 1.0)
        else:
            estimate = declared * rng.uniform(0.85, 1.05)
        return ("fail" if bad else "pass"), {"estimated_monthly_income": round(estimate)}

    def _check_second_appraisal(self, rec, spec, rng):
        appraised, true = rec["app"]["collateral"]["appraisal"]["appraised_value"], rec["truth"]["true_collateral_value"]
        tol = 1 / (1 + self.cfg["signals"]["second_appraisal_gap_max"])
        bad = self._noisy(true < appraised * tol, spec, rng)
        value = min(true, appraised * tol) * rng.uniform(0.94, 1.0) if bad else appraised * rng.uniform(0.94, 1.04)
        return ("fail" if bad else "pass"), {"appraised_value": round(value)}

    def _check_field_visit(self, rec, spec, rng):
        t, f = rec["truth"], self.cfg["fraud"]
        ring = "vehicle_ring" in t["fraud_types"]
        unseen = self._noisy(not t["true_owner"], {**spec, "sens": f["ring_visit_unseen"]} if ring else spec, rng)
        extra = {}
        if self._v5:
            if ring:
                odd = f["ring_visit_use_sens"]["alone" if rec["hidden"]["avoid_ring"] else "coached"]
            else:
                odd = f["use_mismatch"]["family" if rec["app"]["collateral"]["holding"]["acquired_from"] == "family" else "other"]
            extra["vehicle_use_matches"] = not (rec["app"]["collateral"]["type"] in VEHICLE_TYPES and rng.random() < odd)
        if rec["hidden"].get("avoid_ring"):
            spec = {**spec, "sens": self.cfg["fraud"]["avoid_ring_visit_sens"]}
        other_user = self._noisy("nominee_borrower" in t["fraud_types"], spec, rng)
        return ("fail" if unseen or other_user else "pass"), {"collateral_seen": not unseen, "borrower_is_user": not other_user, **extra}

    def _check_income_issuer_check(self, rec, spec, rng):
        """ถามผู้ออกเอกสารรายได้ พบเอกสารที่ถูกแก้หรือทำขึ้น แต่ไม่พบผู้ออกที่ร่วมมือหรือรายได้ที่สร้างไว้ล่วงหน้า"""
        hidden = rec["hidden"]
        shown = {d["doc_type"] for d in rec["app"]["documents"]} | set(hidden.get("supplied", ()))
        if not shown & set(INCOME_DOCS):
            return "inconclusive", {}   # ยังไม่มีเอกสารให้ถาม
        false = {d["doc_type"] for d in hidden.get("altered", ())} & set(INCOME_DOCS)
        if "employer_collusion" in hidden["plan"]:
            false.discard("salary_slip")   # นายจ้างที่ร่วมมือยืนยันให้
        bad = self._noisy(bool(false), spec, rng)
        return ("fail" if bad else "pass"), {"document_confirmed": not bad}

    def _check_previous_owner_check(self, rec, spec, rng):
        """ถามเจ้าของเดิมว่าขายหรือยกให้ผู้กู้จริงหรือไม่ ขบวนการที่เตรียมมาดีซักซ้อมเจ้าของเดิมไว้"""
        ring = rec["hidden"]["plan"].get("vehicle_ring")
        if ring is not None:
            spec = {**spec, "sens": spec["sens"] - self.cfg["fraud"]["ring_coaching"] * ring}
        bad = self._noisy(not rec["truth"]["true_owner"], spec, rng)
        return ("fail" if bad else "pass"), {"sale_confirmed": not bad}
