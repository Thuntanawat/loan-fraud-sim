{
const $ = i => document.getElementById(i);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const nf = n => Number(n).toLocaleString('en-US'), pc = (x, d = 0) => x == null || Number.isNaN(x) ? '–' : (x * 100).toFixed(d) + '%';
const TH = {
  motorcycle: 'มอเตอร์ไซค์', car: 'รถยนต์', pickup: 'รถกระบะ', truck_10w: 'รถสิบล้อ', farm_vehicle: 'รถเกษตร', land: 'ที่ดิน', housing: 'ที่อยู่อาศัย',
  income_inflation: 'แจ้งรายได้สูงเกินจริง', occupation_fabrication: 'แจ้งอาชีพเท็จ', document_forgery: 'เอกสารปลอม', collateral_overvaluation: 'ราคาประเมินเกินจริง',
  condition_misrepresentation: 'ปิดบังสภาพทรัพย์', double_pledge: 'ใช้ทรัพย์เดียวยื่นหลายสาขา', ownership_fraud: 'ไม่ใช่เจ้าของจริง', identity_misuse: 'ใช้ตัวตนผู้อื่น', nominee_borrower: 'กู้แทนผู้อื่น', debt_concealment: 'ปิดบังหนี้เดิม',
  loan_stacking: 'กู้ซ้อนหลายสาขา', appraiser_collusion: 'ผู้ประเมินร่วมมือ', employer_collusion: 'นายจ้างร่วมมือ', staged_income: 'สร้างประวัติรายได้ล่วงหน้า', strategic_default: 'ตั้งใจจ่ายไม่กี่งวดแล้วทิ้งหนี้', vehicle_ring: 'ใช้รถที่ขบวนการให้ยืมมาจำนำ',
  ltv_high: 'LTV สูง', dsr_high: 'DSR สูง', tamper_high: 'เอกสารมีร่องรอยแก้ไข', appraisal_gap: 'ราคาประเมินสูงกว่าราคากลาง', new_job: 'เพิ่งเริ่มงาน', informal_income: 'รายได้ไม่ประจำ',
  chk_credit_bureau: 'เครดิตบูโรไม่ผ่าน', chk_internal_duplicate_search: 'พบใบสมัครซ้ำ', chk_registry_lookup: 'ทะเบียนทรัพย์ไม่ตรง', chk_identity_check: 'ยืนยันตัวตนไม่ผ่าน',
  chk_employer_callback: 'นายจ้างไม่ยืนยัน', chk_income_crosscheck: 'รายได้ไม่สอดคล้อง', chk_second_appraisal: 'ประเมินซ้ำไม่ผ่าน', chk_field_visit: 'ลงพื้นที่ไม่ผ่าน', chk_income_issuer_check: 'ผู้ออกเอกสารรายได้ไม่ยืนยัน', chk_previous_owner_check: 'เจ้าของเดิมไม่ยืนยันการขาย',
  o_fraud: 'เป็นเคสทุจริต', o_approved: 'ทุจริตผ่านอนุมัติ', o_blocked: 'ทุจริตถูกบล็อก', o_goodrej: 'สุจริตถูกปฏิเสธ',
  fraud_approved: 'ทุจริตผ่านอนุมัติ', fraud_blocked: 'ทุจริตถูกบล็อก', good_approved: 'สุจริตผ่านอนุมัติ', good_rejected: 'สุจริตถูกปฏิเสธ' };
// คำแปลรหัสเหตุผลจาก simulation/loansim/codes.py
Object.assign(TH, {
 "REPAYMENT_RISK": "มีความเสี่ยงสูงที่จะไม่ชำระหนี้คืน",
 "LTV_OVER_LIMIT": "วงเงินต่อมูลค่าหลักประกันเกินเกณฑ์",
 "DSR_OVER_LIMIT": "ภาระหนี้ต่อรายได้เกินเกณฑ์",
 "RESIDUAL_INCOME_LOW": "เงินเหลือหลังชำระหนี้ไม่พอดำรงชีพ",
 "IRR_OVER_LEGAL_CAP": "ดอกเบี้ยรวมค่าธรรมเนียมเกินเพดานกฎหมาย ต้องปรับเงื่อนไข",
 "INCOME_BELOW_MIN": "รายได้ต่ำกว่าขั้นต่ำ",
 "AGE_OUT_OF_RANGE": "อายุไม่อยู่ในเกณฑ์",
 "JOB_TENURE_SHORT": "อายุงานสั้นกว่าเกณฑ์",
 "TERM_OVER_LIMIT": "ระยะเวลาผ่อนเกินเกณฑ์",
 "AMOUNT_OVER_LIMIT": "วงเงินเกินเพดานผลิตภัณฑ์",
 "COLLATERAL_TOO_OLD": "หลักประกันอายุเกินเกณฑ์",
 "CREDIT_OVERDUE": "มีประวัติค้างชำระเกินเกณฑ์",
 "DOC_MISSING": "เอกสารไม่ครบ",
 "DOC_TAMPER_SUSPECTED": "เอกสารมีสัญญาณถูกแก้ไข",
 "INCOME_DOC_MISMATCH": "รายได้ที่แจ้งไม่ตรงกับเอกสาร",
 "OWNER_DOC_MISMATCH": "ชื่อเจ้าของในเอกสารหลักประกันไม่ตรงผู้กู้",
 "APPRAISAL_GAP": "ราคาประเมินสูงกว่าราคากลางผิดปกติ",
 "DEBT_UNDISCLOSED": "พบหนี้ที่ไม่ได้แจ้ง",
 "DUPLICATE_PERSON": "ผู้กู้มีใบสมัครอื่น",
 "SHARED_CONTACT": "ใช้เบอร์หรือที่อยู่ร่วมกับผู้กู้รายอื่น",
 "DUPLICATE_COLLATERAL": "หลักประกันนี้ถูกยื่นในใบสมัครอื่น",
 "OWNER_MISMATCH": "ทะเบียนระบุเจ้าของเป็นบุคคลอื่น",
 "LIEN_FOUND": "หลักประกันติดภาระผูกพัน",
 "IDENTITY_NOT_MATCHED": "ตัวตนไม่ตรงกับหลักฐาน",
 "EMPLOYMENT_NOT_CONFIRMED": "ยืนยันอาชีพหรือนายจ้างไม่ได้",
 "INCOME_NOT_SUPPORTED": "ผลตรวจรายได้ต่ำกว่าที่แจ้ง",
 "SECOND_APPRAISAL_LOW": "ผลประเมินซ้ำต่ำกว่าราคาประเมินเดิม",
 "COLLATERAL_NOT_SEEN": "ลงพื้นที่แล้วไม่พบหลักประกัน",
 "BORROWER_NOT_USER": "ผู้กู้ไม่ใช่ผู้ใช้เงินหรือผู้ใช้ทรัพย์จริง",
 "RECENT_TRANSFER": "รถเพิ่งเปลี่ยนชื่อเจ้าของ",
 "TRANSFER_PENDING": "แจ้งโอนรถแล้ว แต่ทะเบียนยังไม่อัปเดต",
 "HOLDING_MISMATCH": "ระยะเวลาที่แจ้งว่าถือครองไม่ตรงกับวันโอนในทะเบียน",
 "VEHICLE_USE_MISMATCH": "การใช้รถไม่สอดคล้องกับผู้กู้",
 "INCOME_DOC_NOT_CONFIRMED": "ผู้ออกเอกสารรายได้ไม่ยืนยันว่าเอกสารถูกต้อง",
 "PREVIOUS_OWNER_DISPUTES": "เจ้าของเดิมไม่ยืนยันว่าขายหรือยกรถให้ผู้กู้",
 "FRAUD_SCORE_HIGH": "คะแนนเสี่ยงทุจริตสูงเกินเกณฑ์",
 "OFFICER_RULE": "เข้ากฎที่ Agent เจ้าหน้าที่สร้างเอง",
 "ALL_CHECKS_PASSED": "ผ่านเกณฑ์และการตรวจสอบที่กำหนด",
 "RANDOM_FIELD_VISIT": "สุ่มลงพื้นที่ตรวจ",
 "UNRESOLVED_AFTER_MAX_ROUNDS": "ยังหาข้อสรุปไม่ได้เมื่อครบจำนวนรอบ" });
const th = k => TH[k] || k;   // รหัสใหม่ที่ยังไม่มีคำแปลจะแสดงรหัสเดิม
const RC = { fraud_approved: 'var(--cust)', fraud_blocked: 'var(--off)', good_approved: 'var(--line)', good_rejected: 'var(--hon)' };
const demo = document.documentElement.dataset.mode === 'demo', still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let rows = [], meta = {}, epoch = 0, last = 0, paused = false, sel = null, selPath = null, selRule = null, rules = null, points = null, prog = null, exams = null, hist = null, comp = null, scenes = null, rings = null, runs = [], pickRunId = null, sideV = '', edges = [], fail = 0, lastNew = Date.now();

/* ---------- รับข้อมูล ---------- */
let feed = null;
let demoN = 0;
async function demoPull() {
  if (!feed) {
    const run = runs.find(x => x.id === pickRunId) || runs[0], r = await fetch(run ? run.file : 'demo_rounds.json');
    if (!r.ok) throw Error(r.status);
    const id = pickRunId, f = await r.json();
    if (id !== pickRunId) return demoPull();   // เปลี่ยนรุ่นระหว่างโหลด
    feed = f; feed.t0 = Date.now(); feed.epoch = ++demoN;
  }
  const upto = Math.min(feed.rounds.length, feed.start + Math.floor((Date.now() - feed.t0) / 1000));
  const seen = feed.rounds.slice(0, upto), t = { n: 0, fraud: 0, ...Stats.money(seen) };
  for (const r of seen) { t.n += r.w || 1; t.fraud += r.fraud * (r.w || 1); }
  return { epoch: feed.epoch, sample: true, demo: true, side: feed.side, side_v: 'demo' + feed.epoch, label: feed.label, note: feed.note, ended: upto === feed.rounds.length && feed.start < upto, source: feed.source, totals: t, last: upto, keep: 20000, thresholds: feed.thresholds, rounds: seen.slice(epoch === feed.epoch ? last : 0) };
}
async function livePull() {
  const r = await fetch(`api/rounds?epoch=${epoch}&after=${last}&side_v=${encodeURIComponent(sideV)}`);
  if (!r.ok) throw Error(r.status);
  return r.json();
}
async function pull() {
  let more = false;
  if (!paused) try {
    const d = await (demo ? demoPull() : livePull());
    const reset = d.epoch !== epoch;
    if (reset) { rows = []; last = 0; epoch = d.epoch; sel = selPath = selRule = null; }
    if (d.rounds.length) {
      rows = rows.concat(d.rounds); last = d.rounds.at(-1).s; lastNew = Date.now();
      if (rows.length > d.keep) rows = rows.slice(-d.keep);
    }
    const newSide = d.side_v !== sideV;
    if (newSide) { rules = d.side.rules; points = d.side.points; prog = d.side.progress; exams = d.side.exams; hist = d.side.history; comp = d.side.compare; scenes = d.side.scenes; rings = d.side.rings; sideV = d.side_v; }
    more = last < d.last; meta = d; fail = 0;
    if (!more && (d.rounds.length || reset || newSide)) draw();
  } catch (e) { fail++; }
  chrome();
  setTimeout(pull, more ? 0 : 2000);
}
function chrome() {
  $('sample').hidden = !meta.sample;
  document.querySelector('#sample b').textContent = meta.label || 'ข้อมูลตัวอย่าง';
  $('sampletext').textContent = (meta.note || 'สร้างขึ้นเพื่อลองระบบ ความสัมพันธ์ที่เห็นถูกตั้งไว้ในโค้ด ยังไม่ใช่ผลจาก Agent จริง') + (meta.ended ? ' (เล่นครบแล้ว โหลดหน้าใหม่เพื่อเริ่มอีกครั้ง)' : '');
  const w = fail > 1 ? 'ติดต่อ server ไม่ได้ ตัวเลขบนจอเป็นค่าล่าสุดที่ได้รับ กำลังลองใหม่'
    : meta.error ? 'อ่านข้อมูลไม่สำเร็จ: ' + meta.error
    : meta.bad_lines ? `ข้ามข้อมูลที่อ่านไม่ได้ ${nf(meta.bad_lines)} บรรทัด` : '';
  $('warn').hidden = !w; $('warn').firstElementChild.textContent = w;
  const ago = Math.round((Date.now() - lastNew) / 1000);
  $('status').textContent = !rows.length ? (fail ? 'ยังเชื่อมต่อไม่ได้' : 'ยังไม่มีรอบที่ตัดสินจบ')
    : `${paused ? 'พักหน้าจออยู่ (Agent ยังทำงานต่อ)' : ago < 10 ? 'กำลังอัปเดต' : `รอบใหม่ล่าสุดมาเมื่อ ${ago < 120 ? ago + ' วินาที' : nf(Math.round(ago / 60)) + ' นาที'}ก่อน (Agent บันทึกเป็นชุด)`} · รอบล่าสุดที่ ${nf(last)} · ชุดข้อมูล ${meta.source}`;
}

/* ---------- สรุป ---------- */
const view = () => {
  const c = $('col').value, r = c ? rows.filter(x => x.col === c) : rows, w = +$('win').value;
  return w ? r.slice(-w) : r;
};
// n, k ถ่วงน้ำหนักการสุ่มเก็บ ส่วน eff คือขนาดตัวอย่างที่มีผล ใช้กับช่วงความเชื่อมั่น
const rate = (v, all, hit) => { let n = 0, k = 0, q = 0; for (const r of v) if (all(r)) { const w = r.w || 1; n += w; q += w * w; if (hit(r)) k += w; } return { n: Math.round(n), k: Math.round(k), p: n ? k / n : null, eff: q ? n * n / q : 0 }; };
const M = [
  { t: 'ทุจริตผ่านอนุมัติ', of: 'ของเคสทุจริต', c: 'var(--cust)', f: v => rate(v, r => r.fraud, r => r.res === 'fraud_approved') },
  { t: 'เจ้าหน้าที่ตัดสินถูก', of: 'ของทุกรอบ', c: 'var(--off)', f: v => rate(v, () => true, r => r.win === 'officer') },
  { c: 'var(--hon)' }];
/* ถ้าข้อมูลบอกว่าใครควรผ่าน จะนับเฉพาะการปฏิเสธผิดคน ไม่อย่างนั้นนับสุจริตที่ถูกปฏิเสธทุกเหตุผล */
function honest(known) {
  TH.o_goodrej = known ? 'ปฏิเสธผิดคน' : 'สุจริตถูกปฏิเสธ'; COND.o_goodrej = known ? 'ในคนสุจริตที่ควรผ่าน ' : 'ในเคสสุจริต ';
  Object.assign(M[2], known
    ? { t: 'ปฏิเสธผิดคน', of: 'ของสุจริตที่ควรผ่าน', f: v => rate(v, r => !r.fraud && r.el === 1, r => r.res === 'good_rejected') }
    : { t: 'สุจริตถูกปฏิเสธทุกเหตุผล', of: 'ของเคสสุจริต', f: v => rate(v, r => !r.fraud, r => r.res === 'good_rejected') });
}
let V = [];
function draw() {
  if ($('live').hidden) return;   // วาดใหม่เมื่อกลับมาหน้านี้
  V = view();
  { const g = V.filter(r => !r.fraud); honest(g.length > 0 && g.every(r => 'el' in r)); }
  const m = M.map(x => x.f(V)), T = meta.totals || {};
  $('wnote').hidden = !V.some(r => r.w);
  $('title').textContent = !V.length ? 'ยังไม่มีผลให้แสดง' : m[0].n ? `ลูกค้าทุจริตผ่านอนุมัติ ${pc(m[0].p)} ใน ${nf(V.length)} รอบล่าสุด` : `ยังไม่มีเคสทุจริตใน ${nf(V.length)} รอบล่าสุด`;
  const mv = Stats.money(V);
  $('kpi').innerHTML = [[nf(T.n || 0), 'รอบทั้งหมดของการรันนี้', `ทุจริต ${nf(T.fraud || 0)} รอบ`],
    ...M.map((x, i) => [pc(m[i].p, 1), x.t, `${nf(m[i].k)} จาก ${nf(m[i].n)} ${x.of}`]),
    [baht(mv.amt_fraud), 'วงเงินที่ทุจริตผ่าน', `${pc(mv.amt ? mv.amt_fraud / mv.amt : null, 1)} ของวงเงินที่อนุมัติ`]]
    .map(([a, b, c]) => `<div><b>${a}</b><span>${b}</span><span class="dim">${c}</span></div>`).join('');
  const th0 = meta.thresholds;
  if (th0) $('thr').textContent = `เกณฑ์แบ่งปัจจัย (ค่าสมมติ แก้ได้ใน config.json): LTV เกิน ${pc(th0.ltv_high)}, DSR เกิน ${pc(th0.dsr_high)}, คะแนนร่องรอยแก้ไขตั้งแต่ ${th0.tamper_high}, ราคาประเมินสูงกว่าราคากลางตั้งแต่ ${pc(th0.appraisal_over_reference - 1)}, อายุงานต่ำกว่า ${th0.new_job_months} เดือน`;
  drawMoney(mv); drawHistory(); drawPaths(); drawSales(); drawKpi(); drawRings(); drawDocs(); drawProgress(); drawDebt(); drawNet(); drawRules(); drawPoints(); drawWr(); drawCols(); drawCases();
}

/* ---------- วงเงิน ---------- */
function baht(x) { return x >= 1e9 ? '฿' + (x / 1e9).toFixed(2) + ' พันล้าน' : x >= 1e6 ? '฿' + (x / 1e6).toFixed(1) + ' ล้าน' : '฿' + nf(Math.round(x)); }
const seg = (m, cls, max) => {
  const f = m.amt ? m.amt_fraud / m.amt : 0, show = cls ? () => '' : p => p >= .08 ? pc(p) : '';
  return `<div class="seg ${cls}" style="width:${m.amt / max * 100}%">` + [[f, 'var(--cust)'], [1 - f, 'var(--grey)']].filter(x => x[0] > 0).map(([p, c]) => `<i style="flex:${p} 1 0;background:${c}">${show(p)}</i>`).join('') + '</div>';
};
const mtip = (name, m) => `${name}\nอนุมัติทั้งหมด ${baht(m.amt)}\nให้เคสทุจริต ${baht(m.amt_fraud)} (${pc(m.amt ? m.amt_fraud / m.amt : null, 1)})\nให้เคสสุจริต ${baht(m.amt - m.amt_fraud)}`;
function drawMoney(mv) {
  const row = (name, m) => {
    const e = 1.96 * Math.sqrt(m.amt_var || 0);
    return `<div class="mrow" data-t="${mtip(name, m)}"><p>${name}: อนุมัติ <b>${baht(m.amt)}</b>${e ? ` (± ${baht(e)})` : ''} ทุจริตผ่าน <b>${baht(m.amt_fraud)}</b> คิดเป็น <b>${pc(m.amt ? m.amt_fraud / m.amt : null, 1)}</b></p>${m.amt ? seg(m, '', m.amt) : ''}</div>`;
  };
  const c = $('col').value, no = V.filter(r => r.no);
  $('mbars').innerHTML = row('ทุกประเภทตั้งแต่เริ่ม', meta.totals) + row(`${c ? TH[c] + ' ' : ''}${nf(V.length)} รอบล่าสุด`, mv)
    + (no.length ? `<p class="dim">ลูกค้าไม่รับข้อเสนอราว ${nf(Math.round(no.reduce((a, r) => a + (r.w || 1), 0)))} ใบในช่วงนี้ จึงไม่นับวงเงิน</p>` : '');
  const d = COLS.map(k => ({ k, m: Stats.money(V.filter(r => r.col === k)) })), max = Math.max(1, ...d.map(x => x.m.amt));
  $('mcols').innerHTML = d.map(x => `<div class="row" data-t="${mtip(TH[x.k], x.m)}"><span>${TH[x.k]}</span><span>${x.m.amt ? seg(x.m, 's', max) : '<span class="dim">ไม่มีวงเงินอนุมัติในช่วงนี้</span>'}</span><b>${pc(x.m.amt ? x.m.amt_fraud / x.m.amt : null)}</b></div>`).join('');
  for (const r of document.querySelectorAll('#mbars > *, #mcols > *')) { r.onpointermove = e => tip(e, r.dataset.t); r.onpointerleave = () => tip(); }
  $('mtab').innerHTML = '<thead><tr><th>หลักประกัน</th><th class="num">อนุมัติทั้งหมด</th><th class="num">ทุจริตผ่าน</th><th class="num">สุจริต</th><th class="num">ร้อยละทุจริต</th></tr></thead><tbody>' + d.map(x => `<tr><td>${TH[x.k]}</td><td class="num">${baht(x.m.amt)}</td><td class="num">${baht(x.m.amt_fraud)}</td><td class="num">${baht(x.m.amt - x.m.amt_fraud)}</td><td class="num">${pc(x.m.amt ? x.m.amt_fraud / x.m.amt : null, 1)}</td></tr>`).join('') + '</tbody>';
}

/* ---------- เส้นทางที่หลุด ---------- */
const joinTH = a => a.map(th).join(' + ');
const sigTH = a => a.length ? joinTH(a) : 'ไม่พบสัญญาณผิดปกติ';
let PP = [];
function drawPaths() {
  const by = $('by').value, side = $('side2').value, s = $('pg'), min = +$('min').value;
  const top = side === 'both' ? 5 : 8, PA = Stats.paths(V, by, top), PB = Stats.paths(V, by, top, 'fraud_blocked');
  PP = [...side === 'stop' ? [] : PA.list, ...side === 'slip' ? [] : PB.list];
  if (selPath && !PP.some(p => p.key === selPath)) selPath = null;
  const all0 = PA.tot.n + PB.tot.n, cov = (P, t) => `${P.list.length} เส้นทาง${t}แรกจาก ${nf(P.distinct)} เส้นทาง (${pc(P.list.reduce((a, p) => a + p[by], 0) / (P.tot[by] || 1))} ของที่${t}ทั้งหมด)`;
  $('phead').textContent = all0 ? `ทุจริตในช่วงนี้หลุด ${pc(PA.tot.n / all0)} ถูกหยุด ${pc(PB.tot.n / all0)}` : 'เส้นทางของเคสทุจริต';
  $('pnote').textContent = all0 ? `แสดง ${[side !== 'stop' && cov(PA, 'หลุด'), side !== 'slip' && cov(PB, 'ถูกหยุด')].filter(Boolean).join(' และ ')} เส้นหนาคือมีมาก กดเพื่อกรองเคสด้านล่าง` : 'ยังไม่มีเคสทุจริตในช่วงนี้';
  const max = Math.max(1, ...PP.map(p => p[by]));
  for (const p of PP) p.w = Math.max(3, 44 * p[by] / max);
  const lines = a => { const o = []; for (let i = 0; i < a.length; i += 2) o.push(a.slice(i, i + 2).map(th).join(' + ') + (i + 2 < a.length ? ' +' : '')); return o.length ? o : ['ไม่พบสัญญาณผิดปกติ']; };
  const W = Math.max(760, s.clientWidth || 0);
  const col = pick => { const m = new Map(); for (const p of PP) { const a = pick(p), k = a.join('+'); if (!m.has(k)) m.set(k, { k, t: lines(a), h: 0 }); m.get(k).h += p.w + 2; } return m; };
  const A = col(p => p.strat), E = col(p => p.sig);
  // คอลัมน์ซ้ายวางป้ายข้างจุด คอลัมน์กลางวางป้ายเหนือจุด
  const need = (n, left) => left ? Math.max(n.h, n.t.length * 19) + 18 : n.h + n.t.length * 19 + 20;
  const sum = (m, l) => [...m.values()].reduce((a, n) => a + need(n, l), 0);
  const H = Math.max(PP.length > 4 ? 560 : 260, sum(A, true), sum(E, false)) + 50, X = [W * .4, W * .66, W - 120], O = [['fraud_approved', 'ผ่านอนุมัติ', 'var(--cust)'], ['fraud_blocked', 'ถูกหยุด', 'var(--off)']].map(([k, t, c]) => { const q = PP.filter(p => p.res === k); return { k, t, c, h: q.reduce((a, p) => a + p.w + 2, 0) }; }).filter(x => x.h);
  const lay = (m, l) => { const gap = (H - 50 - sum(m, l)) / (m.size || 1); let y = 36; for (const n of m.values()) { const h = need(n, l) + gap; n.y = l ? y + (h - n.h) / 2 : y + gap / 2 + n.t.length * 19 + 8; n.o = n.i = 0; y += h; } };
  lay(A, true); lay(E, false);
  { const free = (H - 50 - O.reduce((a, x) => a + x.h, 0)) / O.length; let y = 36; for (const x of O) { x.y = y + free / 2; x.o = 0; y += x.h + free; } }
  const curve = (x1, y1, x2, y2) => `M${x1},${y1}C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}`;
  let o = [['วิธีทุจริตที่ใช้ร่วมกัน', X[0] - 14, 'end'], ['สิ่งที่เจ้าหน้าที่พบ', X[1], 'middle'], ['ผลลัพธ์', X[2] + 14, 'start']].map(([t, x, a]) => `<text class="head" x="${x}" y="20" text-anchor="${a}">${t}</text>`).join('');
  PP.forEach((p, i) => {
    const a = A.get(p.strat.join('+')), e = E.get(p.sig.join('+')), h = p.w / 2;
    const y0 = a.y + a.o + h, y1 = e.y + e.i + h, out = O.find(x => x.k === p.res), y2 = out.y + out.o + h;
    a.o += p.w + 2; e.i += p.w + 2; out.o += p.w + 2;
    o += `<path class="rib${p.res === 'fraud_blocked' ? ' stop' : ''}" data-i="${i}" stroke-width="${p.w.toFixed(1)}" d="${curve(X[0], y0, X[1], y1)}L${X[1] + 6},${y1}${curve(X[1] + 6, y1, X[2], y2).replace('M', 'L')}"/>`;
  });
  const bar = (x, y, h, c) => `<rect x="${x}" y="${y}" width="6" height="${Math.max(3, h - 2)}" rx="2" fill="${c}"/>`;
  for (const n of A.values()) o += bar(X[0] - 6, n.y, n.h, 'var(--ink)') + n.t.map((t, i) => `<text x="${X[0] - 14}" y="${n.y + n.h / 2 + 4 + (i - (n.t.length - 1) / 2) * 19}" text-anchor="end">${esc(t)}</text>`).join('');
  for (const n of E.values()) o += bar(X[1], n.y, n.h, 'var(--grey)') + n.t.map((t, i) => `<text x="${X[1] + 3}" y="${n.y - 8 - (n.t.length - 1 - i) * 19}" text-anchor="middle">${esc(t)}</text>`).join('');
  for (const x of O) o += bar(X[2], x.y, x.h, x.c) + `<text x="${X[2] + 14}" y="${x.y + x.h / 2 + 4}">${x.t}</text>`;
  s.setAttribute('height', H); s.innerHTML = o;
  const rateT = p => p.all.rows >= min ? `วิธีนี้หลุดรวม ${pc(p.all.slipped / p.all.tried)} ของที่ลอง (${nf(Math.round(p.all.slipped))} จาก ${nf(Math.round(p.all.tried))})` : `ลองวิธีนี้น้อยกว่า ${min} เคส จึงไม่แสดงอัตราหลุด`;
  const text = p => `${joinTH(p.strat)} → ${sigTH(p.sig)}`, num = p => p.res === 'fraud_approved' ? `หลุด ${nf(Math.round(p.n))} เคส · ${baht(p.amt)} · ${rateT(p)}`
    : `ถูกหยุด ${nf(Math.round(p.n))} เคส · ขอ ${baht(p.amt)} · หยุดด้วย ${Object.entries(p.why).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([c, n]) => `${th(c)} ${pc(n / p.n)}`).join(', ')} · ${rateT(p)}`;
  if ($('plist').children.length !== PP.length) $('plist').innerHTML = PP.map((_, i) => `<li><button id="p${i}"></button></li>`).join('');
  PP.forEach((p, i) => { const b = $('p' + i); b.innerHTML = `<i class="dot" style="background:var(--${p.res === 'fraud_approved' ? 'cust' : 'off'})"></i>${esc(text(p))}<small>${num(p)}</small>`; b.onclick = () => pickPath(p.key); });
  for (const r of s.querySelectorAll('.rib')) { const p = PP[r.dataset.i]; r.onclick = () => pickPath(p.key); r.onpointermove = e => tip(e, text(p) + '\n' + num(p)); r.onpointerleave = () => tip(); }
  markPath();
}
/* ประวัติต่อเนื่องของทุกรุ่น แต่ละรุ่นเริ่มเรียนใหม่ เส้นจึงขาดตรงรอยต่อ */
const runName = id => id === 'now' ? 'การรันปัจจุบัน' : 'รุ่น ' + id.slice(1);
function drawHistory() {
  const R = hist?.runs || [];
  $('hist').hidden = !R.length;
  if (!R.length) return;
  const s = $('hs'), w = s.clientWidth, h = 310, l = 44, rr = 8, t = 48, b = 30, sum = (c, i) => c.reduce((a, x) => a + x[i], 0), div = (a, n) => n ? a / n : null;
  let z = 0;
  const P = [], seg = R.map((r, j) => { const from = z; for (const x of r.rows) { P.push({ r, j, a: z + 1, x: z + x[0] / 2, z: z += x[0], v: [div(x[2], x[1]), x[4] == null ? null : div(x[4], x[3])] }); } return { r, from, to: z }; });
  const fraud = R.reduce((a, r) => a + sum(r.rows, 1), 0), slip = R.reduce((a, r) => a + sum(r.rows, 2), 0);
  $('hnote').textContent = `รวม ${nf(z)} ใบสมัครจาก ${R.length} รุ่น มีทุจริต ${nf(fraud)} ใบ หลุด ${nf(slip)} ใบ (${pc(slip / fraud, 1)}) ${R.some(r => r.after) ? R.filter(r => r.after).map(r => `${runName(r.id)} เรียนรู้ต่อจาก${runName(r.after)}`).join(' ') + ' รุ่นอื่นเริ่มใหม่ตั้งแต่ต้น' : 'ทุกรุ่นเริ่มเรียนรู้ใหม่ตั้งแต่ต้น'}`;
  const top = Math.max(...P.flatMap(p => p.v)), max = [.2, .4, .6, .8, 1].find(x => x >= top) || 1, C = ['var(--cust)', 'var(--hon)'];
  const X = v => l + (w - l - rr) * v / z, Y = p => t + (h - t - b) * (1 - p / max);
  let o = seg.map((q, j) => { const newWorld = j && q.r.world !== R[j - 1].world, mid = (X(q.from) + X(q.to)) / 2;
    return (j % 2 ? '' : `<rect x="${X(q.from)}" y="0" width="${X(q.to) - X(q.from)}" height="${h - b}" fill="var(--plane)"/>`) + (j ? `<line x1="${X(q.from)}" x2="${X(q.from)}" y1="0" y2="${h - b}" stroke="var(--ink)" stroke-width="${newWorld ? 2 : 1}"${newWorld ? '' : ' stroke-dasharray="4 4"'}/>` : '')
      + `<text x="${mid}" y="18" text-anchor="middle" style="fill:var(--ink);font-weight:600">${esc(q.r.id === 'now' && w < 600 ? 'ปัจจุบัน' : runName(q.r.id))}</text><text x="${mid}" y="36" text-anchor="middle">${q.r.world ? 'โลก ' + esc(q.r.world) : ''}</text>`; }).join('');
  o += [0, .25, .5, .75, 1].map(q => q * max).map(p => `<line x1="${l}" x2="${w - rr}" y1="${Y(p)}" y2="${Y(p)}" stroke="var(--line)"/><text x="${l - 8}" y="${Y(p) + 4}" text-anchor="end">${pc(p)}</text>`).join('');
  o += `<text x="${l}" y="${h - 8}">ใบที่ 1</text><text x="${w - rr}" y="${h - 8}" text-anchor="end">${nf(z)}</text>`;
  R.forEach((r, j) => C.forEach((c, k) => { const q = P.filter(p => p.j === j && p.v[k] != null); if (q.length) o += `<polyline fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round" points="${q.map(p => X(p.x).toFixed(1) + ',' + Y(p.v[k]).toFixed(1)).join(' ')}"/>`; }));
  s.innerHTML = o + `<line class="xh" y1="${t}" y2="${h - b}" stroke="var(--dim)" visibility="hidden"/>`;
  const xh = s.querySelector('.xh');
  s.onpointermove = e => { const v = e.clientX - s.getBoundingClientRect().left, p = P.reduce((a, q) => Math.abs(X(q.x) - v) < Math.abs(X(a.x) - v) ? q : a);
    xh.setAttribute('x1', X(p.x)); xh.setAttribute('x2', X(p.x)); xh.setAttribute('visibility', 'visible');
    tip(e, `${runName(p.r.id)}: ใบที่ ${nf(p.a)}–${nf(p.z)}\nทุจริตที่หลุด ${pc(p.v[0], 1)}\nสุจริตที่ถูกสงสัยผิด ${p.v[1] == null ? 'ไม่ได้เก็บแยกไว้' : pc(p.v[1], 1)}`); };
  s.onpointerleave = () => { tip(); xh.setAttribute('visibility', 'hidden'); };
  const cmp = (r, p) => { if (!p) return '–'; const d = [r.world !== p.world && 'คนละโลกจำลอง', r.limit !== p.limit && 'คนละเพดาน'].filter(Boolean); return !r.world || !p.world ? 'ไม่ทราบเงื่อนไข' : d.length ? 'ไม่ได้: ' + d.join(' และ') : r.note ? 'ได้คร่าว ๆ: ' + r.note : 'ได้'; };
  const L = ['รุ่น', 'โลกจำลอง', 'เพดานสงสัยผิด', 'ใบสมัคร', 'ทุจริตหลุด ช่วงต้น', 'ทุจริตหลุด ช่วงท้าย', 'สงสัยผิด ช่วงท้าย', 'เทียบกับรุ่นก่อนหน้า'];
  $('htab').innerHTML = `<thead><tr>${L.map((x, i) => `<th${i > 1 && i < 7 ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + R.map((r, j) => { const n = r.rows.length, k = Math.max(1, Math.round(n / 3)), a = r.rows.slice(0, k), e = r.rows.slice(-k);
    const c = [runName(r.id), r.world || 'ไม่ระบุ', r.limit ? r.limit + '%' : 'คนละนิยาม', nf(sum(r.rows, 0)), pc(div(sum(a, 2), sum(a, 1)), 1), pc(div(sum(e, 2), sum(e, 1)), 1), e.some(x => x[4] == null) ? 'ไม่ได้เก็บ' : pc(div(sum(e, 4), sum(e, 3)), 1), cmp(r, R[j - 1])];
    return '<tr>' + c.map((x, i) => `<td data-l="${L[i]}"${i > 1 && i < 7 ? ' class="num"' : ''}>${esc(x)}</td>`).join('') + '</tr>'; }).join('') + '</tbody>';
  const F = hist.fair || [], who = f => OFFICER[f.officer] || f.officer;
  $('hfair').hidden = !F.length;
  $('hfair').innerHTML = '<b>คู่ที่เทียบกันได้ตรง ๆ</b> <span class="dim">ทุจริตที่หลุด ในโลกและกับลูกค้าแบบเดียวกัน เฉลี่ยหลายชุดสุ่ม</span><ul style="margin:4px 0 12px;padding-left:20px">' + F.map(f => `<li>โลก ${esc(f.world)}: ${f.rows.map(r => `${esc(who(r))} ${pc(r.customer_win_rate, 1)}`).join(' → ')}</li>`).join('') + '</ul>';
}
/* ความก้าวหน้าของเจ้าหน้าที่ นับทุกเคสของ run จึงไม่ขึ้นกับตัวกรองช่วงรอบ */
const VERDICT = { '-1': ['หลุดน้อยลง', 'var(--off)'], 0: ['ยังไม่ต่างชัดเจน', 'var(--grey)'], 1: ['หลุดมากขึ้น', 'var(--cust)'] };
const OFFICER = { fixed_rules: 'กฎตายตัว', learning: 'รุ่น 1', rule_maker: 'รุ่น 2', rewarded: 'รุ่น 3', preventive: 'รุ่น 4', prudent: 'รุ่น 5', adaptive: 'รุ่น 6', growing: 'รุ่น 7' };
const officer = r => (OFFICER[r.who || r.officer] || r.who || r.officer) + (r.scene === 'never_adapts' ? ' แบบไม่ปรับตาม KPI' : '');
function drawProgress() {
  const Q = (points || []).filter(p => p.k != null && p.pol != null && p.he), has3 = Q.length >= 6;
  const sat = (points || []).filter(p => p.ex != null);
  $('prog').hidden = !prog && !has3 && sat.length < 2;
  if ($('prog').hidden) return;
  $('exam').hidden = sat.length < 2;
  if (sat.length > 1) {
    const L = [...(exams || []).map((e, i, a) => ({ t: `${OFFICER[e.who] || e.who} เฉลี่ย ${e.seeds} ชุดสุ่ม`, c: i < a.length - 1 ? 'var(--grey)' : 'var(--off)', v: e.at })), { t: 'การรันที่แสดงในหน้านี้', c: 'var(--ink)', v: sat.map(p => [p.z, p.ex]) }];
    const n = Math.max(...L.map(l => l.v.length)), P = Array.from({ length: n }, (_, i) => ({ z: (L.at(-1).v[i] || L.find(l => l.v[i]).v[i])[0], v: L.map(l => l.v[i]?.[1] ?? null) }));
    const lo = Math.floor(Math.min(...P.flatMap(p => p.v.filter(x => x != null))) * 10 - .001) / 10;
    $('exkey').innerHTML = L.map(l => `<span><i style="background:${l.c}"></i>${esc(l.t)} ${pc(l.v[0][1])} → ${pc(l.v.at(-1)[1])}</span>`).join('');
    lines($('ex'), P, L.map(l => l.c), 1, pc, i => `สอบเมื่อครบราว ${nf(P[i].z)} ใบ\n` + L.map((l, j) => `${l.t} ${pc(P[i].v[j], 1)}`).join('\n'), lo);
    $('extab').innerHTML = `<thead><tr><th>สอบเมื่อครบ (ใบ)</th>${L.map(l => `<th class="num">${esc(l.t)}</th>`).join('')}</tr></thead><tbody>` + P.map(p => `<tr><td>${nf(p.z)}</td>${p.v.map(x => `<td class="num">${pc(x, 1)}</td>`).join('')}</tr>`).join('') + '</tbody>';
  }
  $('pgline').hidden = !has3;
  if (has3) {
    const N = [['ทุจริตที่ผ่านเกณฑ์สินเชื่อทั่วไป แล้วหลุด', 'var(--ink)', c => [sum(c, 'k'), sum(c, 'fraud') - sum(c, 'pol')]],
      ['ทุจริตทั้งหมดที่หลุด', 'var(--cust)', c => [sum(c, 'k'), sum(c, 'fraud')]],
      ['คนสุจริตที่ถูกสงสัยผิด', 'var(--hon)', c => [sum(c, 'fa'), sum(c, 'he')]]];
    const sum = (c, k) => c.reduce((a, x) => a + x[k], 0), r = ([k, n]) => n > 0 ? k / n : null;
    const cut = i => Math.round(Q.length * i / 3), T3 = [0, 1, 2].map(i => Q.slice(cut(i), cut(i + 1)));
    const N2 = Q.every(p => p.g != null) ? [...N.slice(0, 2), ['ทุจริตที่หลุดและได้เงินเกินสิทธิ์', '', c => [sum(c, 'g'), sum(c, 'fraud')]], N[2]] : N;
    $('pgsum').innerHTML = `<thead><tr><th>ทุกเคสตั้งแต่เริ่ม</th><th class="num">ช่วงต้น</th><th class="num">ช่วงกลาง</th><th class="num">ช่วงท้าย</th></tr></thead><tbody>` + N2.map(([t, c, f]) => `<tr><td><i class="dot" style="background:${c || 'none'}"></i>${t}</td>${T3.map(q => `<td class="num">${pc(r(f(q)), 1)}</td>`).join('')}</tr>`).join('') + '</tbody>';
    const g = Math.max(1, Math.ceil(Q.length / 25)), P = [];
    for (let i = Q.length; i > 0; i -= g) { const c = Q.slice(Math.max(0, i - g), i); P.unshift({ z: c.at(-1).z, v: N.map(x => r(x[2](c))) }); }
    const top = Math.max(...P.flatMap(p => p.v)), max = [.2, .4, .6, .8, 1].find(x => x >= top) || 1;
    lines($('pl'), P, N.map(x => x[1]), max, pc, i => `ถึงรอบ ${nf(P[i].z)}\n` + N.map((x, j) => `${x[0]} ${pc(P[i].v[j], 1)}`).join('\n'));
  }
  $('pgtypes').hidden = !prog;
  if (!prog) return;
  const min = +$('min').value, G = Stats.progress(prog[$('pby').value], min), n = u => G.rows.filter(r => r.up === u).length;
  const max = Math.max(.1, ...G.rows.flatMap(r => [r.a, r.b])) * 1.05, x = p => (p / max * 100).toFixed(2) + '%', name = r => r.key.split('+').map(th).join(' + ');
  $('pgnote').textContent = `จาก ${G.rows.length} ${$('pby').value === 'types' ? 'วิธี' : 'ชุดวิธี'}ที่มีตัวอย่างพอ: หลุดน้อยลง ${n(-1)}, หลุดมากขึ้น ${n(1)}, ยังไม่ต่างชัดเจน ${n(0)}`;
  $('pgrows').innerHTML = G.rows.map(r => { const [t, c] = VERDICT[r.up]; return `<div class="prow" data-t="${esc(name(r))}\nช่วงต้น ${pc(r.a, 1)} (${nf(r.v[0][0])}/${nf(r.v[0][1])})\nช่วงกลาง ${pc(r.m, 1)} (${nf(r.v[1][0])}/${nf(r.v[1][1])})\nช่วงท้าย ${pc(r.b, 1)} (${nf(r.v[2][0])}/${nf(r.v[2][1])})"><span>${esc(name(r))}</span><span class="dum"><u style="left:${x(Math.min(r.a, r.b))};width:${x(Math.abs(r.d))};background:${c}"></u><i class="o" style="left:${x(r.a)};border-color:${c}"></i><i style="left:${x(r.b)};background:${c}"></i></span><span class="pv">${pc(r.a, 1)} → <b>${pc(r.b, 1)}</b><small>${t}</small></span></div>`; }).join('');
  for (const e of $('pgrows').children) { e.onpointermove = v => tip(v, e.dataset.t); e.onpointerleave = () => tip(); }
  $('pgtab').innerHTML = `<thead><tr><th>วิธี</th><th class="num">ต้น: ผ่าน/ลอง</th><th class="num">กลาง: ผ่าน/ลอง</th><th class="num">ท้าย: ผ่าน/ลอง</th><th class="num">ถูกหยุดช่วงท้าย</th><th class="num">q</th><th>สรุป</th></tr></thead><tbody>` + G.rows.map(r => `<tr><td>${esc(name(r))}</td>${r.v.map(c => `<td class="num">${nf(c[0])}/${nf(c[1])}</td>`).join('')}<td class="num">${pc(1 - r.b, 1)}</td><td class="num">${r.q < .001 ? '<0.001' : r.q.toFixed(3)}</td><td>${VERDICT[r.up][0]}</td></tr>`).join('') + '</tbody>';
}
/* ยอดปล่อยกู้และคุณภาพลูกค้า ตั้งแต่รุ่น 7 */
function drawSales() {
  const Q = (points || []).filter(p => p.gs != null), sum = (c, k) => c.reduce((a, x) => a + (x[k] || 0), 0), p1 = x => x == null || isNaN(x) ? '–' : pc(x, 1), mil = x => (x / 1000).toFixed(1);
  $('sales').hidden = Q.length < 4;
  if (Q.length < 4) return;
  const fill = (id, L, R) => { $(id).innerHTML = `<thead><tr>${L.map((x, i) => `<th${i ? ' class="num"' : ''}>${esc(x)}</th>`).join('')}</tr></thead><tbody>` + R.map(c => '<tr>' + c.map((x, i) => `<td data-l="${esc(L[i])}"${i ? ' class="num"' : ''}>${esc(x)}</td>`).join('') + '</tr>').join('') + '</tbody>'; };
  const M = [['ยอดปล่อยกู้ต่อ 1,000 ใบสมัคร (ล้านบาท)', 'lent_thb_per_case', 1, mil], ['คนสุจริตที่ได้กู้และผ่อนได้ดี', 'good_customers_served_rate', 1, p1], ['คนสุจริตที่ถูกคิดว่าทุจริต', 'false_alarm_rate', -1, p1], ['คนสุจริตที่เข้าเกณฑ์แต่ถูกปฏิเสธทุกเหตุรวมกัน', 'false_reject_rate', -1, p1], ['สินเชื่อที่กลายเป็นหนี้เสีย', 'default_rate', -1, p1],
    ['ทุจริตที่ผ่านอนุมัติ', 'customer_win_rate', -1, p1], ['คนที่จะจ่ายครบ แต่ถูกปฏิเสธเพราะเสี่ยงไม่ชำระ', 'good_payers_refused_rate', -1, p1], ['กำไรต่อใบสมัคร (บาท)', 'profit_thb_per_case', 1, x => nf(Math.round(x))]];
  const [a, b] = (comp || []).filter(r => r.lent_thb_per_case != null).slice(-2);
  $('sac').hidden = !b; $('sanote').hidden = !b;
  if (b) {
    const V = M.map(([t, k, good, f]) => { const up = b[k + '_min'] > a[k + '_max'], down = b[k + '_max'] < a[k + '_min']; return { t, f, k, v: up || down ? (up === good > 0 ? 'ดีขึ้น' : 'แย่ลง') : 'ยังไม่ต่างชัดเจน' }; });
    const L = v => V.filter(x => x.v === v).map(x => x.t.replace(/ \(.*| ต่อ 1,000.*/, '')).join(', ');
    $('sanote').textContent = `เจ้าหน้าที่${officer(b)} เทียบกับ${officer(a)}: ` + ['ดีขึ้น', 'แย่ลง', 'ยังไม่ต่างชัดเจน'].filter(L).map(v => `${v} ${L(v)}`).join(' · ');
    $('sacn').textContent = `ลูกค้าและโลกจำลองเดียวกัน เฉลี่ย ${b.seeds} ชุดสุ่ม ชุดละ ${nf(b.each)} ใบ นับครึ่งหลัง ในวงเล็บคือชุดต่ำสุดถึงสูงสุด ถือว่าต่างเมื่อช่วงไม่ทับกัน`;
    fill('sact', ['เรื่อง', officer(a), officer(b), 'สรุป'], V.map(x => [x.t, ...[a, b].map(r => `${x.f(r[x.k])} (${x.f(r[x.k + '_min'])}–${x.f(r[x.k + '_max'])})`), x.v]));
  }
  const cut = i => Math.round(Q.length * i / 4), T = [0, 1, 2, 3].map(i => Q.slice(cut(i), cut(i + 1))), d = (c, x, y) => sum(c, x) / sum(c, y);
  fill('saq', ['เรื่อง', ...T.map(c => `ถึงใบที่ ${nf(c.at(-1).z)}`)], [['ยอดปล่อยกู้ต่อ 1,000 ใบสมัคร (ล้านบาท)', c => mil(d(c, 'len', 'n'))], ['คนสุจริตที่ได้กู้และผ่อนได้ดี', c => p1(d(c, 'gs', 'ho'))], ['คนสุจริตที่ถูกคิดว่าทุจริต', c => p1(d(c, 'fa', 'he'))], ['สินเชื่อที่กลายเป็นหนี้เสีย', c => p1(d(c, 'd', 'l'))],
    ['เสนอวงเงินต่ำลงแทนการปฏิเสธ (ใบ)', c => nf(sum(c, 'om'))], ['ลูกค้าไม่รับข้อเสนอ', c => p1(d(c, 'od', 'om'))]].map(([t, f]) => [t, ...T.map(f)]));
  const g = Math.max(1, Math.ceil(Q.length / 33)), P = [];
  for (let i = Q.length; i > 0; i -= g) { const c = Q.slice(Math.max(0, i - g), i); P.unshift({ z: c.at(-1).z, v: [d(c, 'gs', 'ho'), d(c, 'd', 'l'), d(c, 'fa', 'he')] }); }
  const top = Math.max(...P.flatMap(p => p.v)), max = [.2, .4, .6, .8, 1].find(x => x >= top) || 1;
  lines($('sal'), P, ['var(--off)', 'var(--cust)', 'var(--hon)'], max, pc, i => `ถึงรอบ ${nf(P[i].z)}\nสุจริตที่ได้กู้และผ่อนได้ดี ${p1(P[i].v[0])}\nหนี้เสีย ${p1(P[i].v[1])}\nสุจริตที่ถูกคิดว่าทุจริต ${p1(P[i].v[2])}`);
}
/* KPI ของเจ้าหน้าที่ ตั้งแต่รุ่น 6 ค่าแต่ละแถวรวม 3 หน้าต่างล่าสุด จึงหยิบทุก 3 แถวให้ช่วงไม่ซ้อนกัน */
const KPI = { fraud_slipped: 'ทุจริตที่ผ่านอนุมัติ', good_turned_away: 'คนสุจริตที่เข้าเกณฑ์แต่ถูกปฏิเสธ', bad_debt_early: 'สินเชื่อที่เป็นหนี้เสียใน 6 เดือน',
  false_suspicion: 'คนสุจริตที่เข้าเกณฑ์แต่ถูกคิดว่าทุจริต', good_customers_served: 'คนสุจริตที่ได้กู้และผ่อนได้ดี' };
function drawKpi() {
  const P = (points || []).filter(p => p.kp).filter((p, i) => i % 3 === 2), p1 = x => x == null ? '–' : pc(x, 1);
  $('goal').hidden = P.length < 2;
  if (P.length < 2) return;
  const ok = k => k[3] == null || (k[2] === 'min' ? k[3] >= k[1] : k[3] <= k[1]), all = p => p.kp.every(ok), half = Math.floor(P.length / 2), H = [P.slice(0, half), P.slice(half)];
  const cnt = (c, f) => `${c.filter(f).length}/${c.length}`, K = P[0].kp.map((k, i) => ({ i, name: KPI[k[0]] || k[0], goal: k[1], dir: k[2] === 'min' ? 'ไม่ต่ำกว่า' : 'ไม่เกิน' }));
  const avg = (c, i) => { const v = c.map(p => p.kp[i][3]).filter(x => x != null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
  const worst = K.map(k => ({ ...k, bad: H[1].filter(p => !ok(p.kp[k.i])).length })), most = Math.max(...worst.map(k => k.bad));
  $('kpnote').textContent = `ครึ่งแรกผ่านครบทุกข้อ ${H[0].filter(all).length} จาก ${H[0].length} ช่วง ครึ่งหลังผ่าน ${H[1].filter(all).length} จาก ${H[1].length} ช่วง` + (most ? ` ข้อที่ตกบ่อยสุดในครึ่งหลังคือ ${worst.filter(k => k.bad === most).map(k => k.name).join(', ')} (${worst.filter(k => k.bad === most).length > 1 ? 'ข้อละ ' : ''}${most} ช่วง)` : '');
  const fill = (id, L, R) => { $(id).innerHTML = `<thead><tr>${L.map((x, i) => `<th${i ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + R.map(c => '<tr>' + c.map((x, i) => `<td data-l="${L[i]}"${i ? ' class="num"' : ''}>${esc(x)}</td>`).join('') + '</tr>').join('') + '</tbody>'; };
  fill('kptab', ['KPI', 'เป้า', 'เฉลี่ยครึ่งแรก', 'เฉลี่ยครึ่งหลัง', 'ช่วงที่ผ่าน ครึ่งแรก', 'ช่วงที่ผ่าน ครึ่งหลัง'], K.map(k => [k.name, `${k.dir} ${pc(k.goal)}`, ...H.map(c => p1(avg(c, k.i))), ...H.map(c => cnt(c, p => ok(p.kp[k.i])))]));
  if ($('kpl').children.length !== K.length) $('kpl').innerHTML = K.map(k => `<div><h3>${esc(k.name)}</h3><svg class="ln" tabindex="0" role="img" aria-label="กราฟเส้น ${esc(k.name)} ดูค่าในตารางด้านล่าง"></svg></div>`).join('');
  const top = i => { const t = Math.max(...P.map(p => Math.max(p.kp[i][3] || 0, p.kp[i][1]))); return [.1, .2, .3, .4, .6, .8, 1].find(x => x >= t) || 1; };
  K.forEach(k => lines($('kpl').children[k.i].querySelector('svg'), P.map(p => ({ z: p.z, v: [p.kp[k.i][3]], bad: !ok(p.kp[k.i]) })), ['var(--ink)'], top(k.i), x => pc(x, Math.abs(x * 100 - Math.round(x * 100)) > 1e-6 ? 1 : 0),
    i => `ถึงรอบ ${nf(P[i].z)}\n${k.name} ${p1(P[i].kp[k.i][3])}\nเป้า${k.dir} ${pc(k.goal)}: ${ok(P[i].kp[k.i]) ? 'ผ่าน' : 'ตก'}`, 0, q => q.bad, k.goal));
  const f = P.filter(p => p.kp.some(k => k[0] === 'fraud_slipped' && !ok(k)));
  $('kpal').textContent = f.length ? `ใน ${f.length} ช่วงที่ทุจริตหลุดเกินเป้า เจ้าหน้าที่เตือนตัวเองจากค่าที่ประเมินได้ ${f.filter(p => p.al).length} ช่วง` : '';
  const C = (comp || []).filter(r => r.kpi_all_met_rate != null), R = C.map(r => [r.kpi_all_met_rate_min, r.kpi_all_met_rate_max]);
  $('kpc').hidden = C.length < 2;
  $('kpch').textContent = C.some(r => r.scene === 'never_adapts') ? 'ถ้าไม่ปรับตัวตาม KPI ผลต่างกันไหม' : 'เทียบกับเจ้าหน้าที่รุ่นก่อนด้วยเป้าเดียวกัน';
  if (C.length < 2) return void rowsOf();
  $('kpcn').textContent = `ลูกค้าและโลกจำลองเดียวกัน เฉลี่ย ${C[0].seeds} ชุดสุ่ม ชุดละ ${nf(C[0].each)} ใบ นับครึ่งหลัง ในวงเล็บคือชุดต่ำสุดถึงสูงสุด ` + (Math.max(...R.map(x => x[0])) <= Math.min(...R.map(x => x[1])) ? 'ช่วงผลของทุกแบบทับกัน จึงยังบอกไม่ได้ว่าแบบไหนดีกว่า' : '');
  fill('kpct', ['เจ้าหน้าที่', 'ช่วงที่ผ่านครบทุกข้อ', 'ทุจริตหลุด', 'สุจริตถูกปฏิเสธทุกเหตุ', 'หนี้เสีย'], C.map(r => [officer(r), `${pc(r.kpi_all_met_rate)} (${pc(r.kpi_all_met_rate_min)}–${pc(r.kpi_all_met_rate_max)})`, p1(r.customer_win_rate), p1(r.false_reject_rate), p1(r.default_rate)]));
  rowsOf();
  function rowsOf() { fill('kpall', ['ถึงรอบ', ...K.map(k => k.name), 'ผ่านครบ'], P.map(p => [nf(p.z), ...p.kp.map(k => p1(k[3]) + (ok(k) ? '' : ' ตก')), all(p) ? 'ผ่าน' : 'ไม่ผ่าน'])); }
}
const WHO = { professional: 'มิจฉาชีพ', in_need: 'คนทั่วไปที่เดือดร้อน' };
function drawWho() {
  const Q = (points || []).filter(p => p.bw), G = {}, cut = Q.length / 2;
  Q.forEach((p, i) => { for (const [k, v] of Object.entries(p.bw)) { const g = G[k] ||= [0, 0, 0, 0, 0]; g[0] += v[0]; g[1] += v[1]; g[2] += v[2]; if (i >= cut) { g[3] += v[0]; g[4] += v[1]; } } });
  const E = Object.entries(G).sort((a, b) => b[1][0] - a[1][0]), L = ['ใครทุจริต', 'ครั้งที่ลอง', 'สำเร็จ', 'ครึ่งแรก', 'ครึ่งหลัง', 'เงินเกินสิทธิ์ต่อครั้งที่ลอง (บาท)'], r = (a, n) => n ? pc(a / n, 1) : '–';
  $('bw').hidden = !E.length;
  $('bwt').innerHTML = `<thead><tr>${L.map((x, i) => `<th${i ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + E.map(([k, g]) => '<tr>' + [esc(WHO[k] || k), nf(g[0]), r(g[1], g[0]), r(g[1] - g[4], g[0] - g[3]), r(g[4], g[3]), nf(Math.round(g[2] / g[0]))].map((x, i) => `<td data-l="${L[i]}"${i ? ' class="num"' : ''}>${x}</td>`).join('') + '</tr>').join('') + '</tbody>';
}
/* ขบวนการจัดหารถ มีตั้งแต่โลก v5: ผู้แนะนำ → ขบวนการ → สาขา */
const REF = { none: 'ไม่มีผู้แนะนำ', dealer: 'เต็นท์รถ', agent: 'นายหน้า', customer: 'ลูกค้าเดิม' };
function drawRings() {
  const R = rings?.rings || [], pick = $('rgpick'), min = +$('min').value, f0 = x => nf(Math.round(x));
  $('ring').hidden = !R.length;
  if (!R.length) return;
  drawWho();
  const ids = R.map(r => r.id).join();
  if (pick.dataset.ids !== ids) { const old = pick.value; pick.dataset.ids = ids; pick.innerHTML = R.map(r => `<option value="${esc(r.id)}">${esc(r.id)} (ผ่าน ${f0(r.k)})</option>`).join(''); if (R.some(r => r.id === old)) pick.value = old; }
  const A = rings.all, g = R.find(r => r.id === pick.value) || R[0];
  $('rgnote').textContent = `พบ ${nf(rings.total)} ขบวนการ ยื่น ${f0(A.n)} ใบ ผ่าน ${f0(A.k)} ใบ (${pc(A.k / A.n, 1)}) รถที่ยึดคืนไม่ได้ ${f0(A.lost)} คัน เงินสูญ ${baht(A.loss)}`;
  const group = key => { const m = new Map(); for (const l of g.links) { const [k, t] = key(l), e = m.get(k) || m.set(k, { k, t, n: 0, a: 0 }).get(k); e.n += l[3]; e.a += l[4]; } return [...m.values()].sort((a, b) => b.n - a.n); };
  let L = group(l => [l[1] || 'none', l[1] ? `${REF[l[0]] || l[0]} ${l[1]}` : REF.none]);
  if (L.length > 8) { const rest = L.slice(7); L = [...L.slice(0, 7), { k: '', t: `ผู้แนะนำอื่น ${rest.length} ราย`, n: rest.reduce((a, x) => a + x.n, 0), a: rest.reduce((a, x) => a + x.a, 0) }]; }
  const B = group(l => [l[2], 'สาขา ' + l[2]]), s = $('rg'), W = Math.max(640, s.clientWidth || 0), body = 200, gap = 26, X = [W * .34, W * .52, W * .74], H = Math.max(L.length, B.length) * gap + body + 50;
  const lay = N => { const free = (H - 50 - body) / N.length; let y = 36 + free / 2; for (const e of N) { e.h = body * e.n / g.n; e.y = y; y += e.h + free; } };
  lay(L); lay(B);
  const top = (H - body + 36 - 14) / 2, link = (x1, y1, x2, y2, h, c) => h > 0 ? `<path fill="none" stroke="${c}" stroke-opacity=".5" stroke-width="${Math.max(1, h).toFixed(1)}" d="M${x1},${y1 + h / 2}C${(x1 + x2) / 2},${y1 + h / 2} ${(x1 + x2) / 2},${y2 + h / 2} ${x2},${y2 + h / 2}"/>` : '';
  const box = (x, y, h) => `<rect x="${x}" y="${y}" width="6" height="${Math.max(3, h)}" rx="2" fill="var(--ink)"/>`;
  let o = [['ผู้แนะนำ', X[0] - 14, 'end'], ['ขบวนการ', X[1] + 3, 'middle'], ['สาขาที่ยื่น', X[2] + 20, 'start']].map(([t, x, a]) => `<text class="head" x="${x}" y="20" text-anchor="${a}">${t}</text>`).join('');
  for (const [N, left] of [[L, true], [B, false]]) { let y = top; for (const e of N) { const a = body * e.a / g.n, b = e.h - a; let yy = e.y;
    for (const [h, c] of [[a, 'var(--cust)'], [b, 'var(--off)']]) { o += left ? link(X[0] + 6, yy, X[1], y, h, c) : link(X[1] + 6, y, X[2], yy, h, c); y += h; yy += h; }
    o += box(left ? X[0] : X[2], e.y, e.h) + `<text x="${left ? X[0] - 14 : X[2] + 20}" y="${e.y + e.h / 2 + 4}" text-anchor="${left ? 'end' : 'start'}">${esc(e.t)} <tspan style="fill:var(--dim)">${f0(e.a)}/${f0(e.n)}</tspan></text>`; } }
  o += box(X[1], top, body) + `<text x="${X[1] + 3}" y="${top - 10}" text-anchor="middle" style="font-weight:600">${esc(g.id)}</text>`;
  s.setAttribute('height', H); s.innerHTML = o;
  const ref = [...new Set(g.links.map(l => l[1]).filter(Boolean))], sent = ref.reduce((a, r) => a + (rings.referrers[r] || 0), 0), own = g.links.reduce((a, l) => a + (l[1] ? l[3] : 0), 0);
  $('rgref').textContent = ref.length ? `ตัวเลขหลังชื่อคือ ผ่าน/ยื่น ผู้แนะนำ ${ref.length} รายนี้ส่งใบสมัครทั้งหมด ${f0(sent)} ใบ เป็นของขบวนการนี้ ${f0(own)} ใบ ชื่อผู้แนะนำอย่างเดียวจึงยังไม่ใช่หลักฐานว่าทุจริต` : 'ตัวเลขหลังชื่อคือ ผ่าน/ยื่น';
  const C = ['ขบวนการ', 'ยื่น (ใบ)', 'ผ่าน (ใบ)', 'อัตราผ่าน', 'สาขา', 'ผู้แนะนำ', 'รถที่ยึดคืนไม่ได้', 'เงินสูญ'];
  $('rgtab').innerHTML = `<thead><tr>${C.map((x, i) => `<th${i ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + R.slice(0, 10).map(r => { const u = i => new Set(r.links.map(l => l[i]).filter(Boolean)).size;
    return '<tr>' + [esc(r.id), f0(r.n), f0(r.k), r.kept < min ? 'ตัวอย่างน้อย' : pc(r.k / r.n, 1), u(2), u(1), f0(r.lost), baht(r.loss)].map((x, i) => `<td data-l="${C[i]}"${i ? ' class="num"' : ''}>${x}</td>`).join('') + '</tr>'; }).join('') + '</tbody>';
}
/* เอกสารที่ไม่จริง: r.fd = [เอกสาร, แบบ, ผลตรวจ 0 ไม่ได้ตรวจ 1 ไม่พบ 2 ไม่ชัด 3 พบ, คะแนนร่องรอย] */
const DOC = { salary_slip: 'สลิปเงินเดือน', bank_statement: 'รายการเดินบัญชี', income_certificate: 'หนังสือรับรองรายได้', national_id_card: 'บัตรประชาชน', vehicle_registration: 'เล่มทะเบียนรถ', title_deed: 'โฉนดที่ดิน', appraisal_report: 'รายงานประเมินราคา', income_doc: 'เอกสารรายได้ (ไม่ได้บันทึกว่าใบไหน)' };
const HOW = { figures_altered: ['ตัวเลขรายได้ถูกแก้ให้สูงกว่าจริง', 'ตรวจรายได้ไขว้'], genuine_but_staged: ['เอกสารจริง แต่รายได้ในช่วงนั้นถูกจัดฉากไว้ก่อน', 'ตรวจรายได้ไขว้'], genuine_by_collusion: ['นายจ้างที่ร่วมมือออกให้ แต่เนื้อหาเท็จ', 'ตรวจรายได้ไขว้'], issuer_did_not_issue: ['อ้างนายจ้างที่ไม่ได้จ้างและไม่ได้ออกให้', 'โทรถามนายจ้าง'],
  owner_altered: ['ชื่อเจ้าของถูกเปลี่ยนเป็นผู้กู้', 'ตรวจทะเบียนทรัพย์'], belongs_to_other: ['เป็นบัตรของคนอื่น', 'ตรวจตัวตน'], content_fabricated: ['ทำขึ้นเองทั้งฉบับ แต่ตัวเลขตรงความจริง', 'ดูร่องรอยแก้ไขในเอกสาร'], sham_transfer: ['โอนชื่อชั่วคราวเพื่อใช้กู้ ไม่ได้ขายจริง', 'สอบถามเจ้าของเดิม'], lien_hidden: ['ภาระผูกพันถูกลบออกจากเอกสาร', 'ตรวจทะเบียนทรัพย์'], value_inflated: ['ราคาสูงเกินจริง', 'ประเมินราคาซ้ำ'], appraisal_collusion: ['ผู้ประเมินที่ร่วมมือออกให้ ราคาสูงเกินจริง', 'ประเมินราคาซ้ำ'] };
const DENY = ['figures_altered', 'content_fabricated', 'issuer_did_not_issue'];
let issuer = false;   // โลก v6 ขึ้นไปถามผู้ออกเอกสารรายได้ได้
const howOf = (d, h) => { const x = HOW[d === 'appraisal_report' && h === 'genuine_by_collusion' ? 'appraisal_collusion' : h] || [h, '–']; return issuer && DENY.includes(h) ? [x[0], h === 'content_fabricated' ? 'ถามผู้ออกเอกสาร' : x[1] + ' หรือถามผู้ออกเอกสาร'] : x; };
const NODOC = { vehicle_ring: ['previous_owner_check', 'สอบถามเจ้าของเดิม'], strategic_default: ['', 'ไม่มีการตรวจใดเห็น ต้องประเมินความเสี่ยงไม่ชำระ'], loan_stacking: ['internal_duplicate_search', 'ค้นใบสมัครซ้ำ'], double_pledge: ['internal_duplicate_search', 'ค้นใบสมัครซ้ำ'], nominee_borrower: ['field_visit', 'ลงพื้นที่'], condition_misrepresentation: ['second_appraisal', 'ประเมินราคาซ้ำ'], debt_concealment: ['credit_bureau', 'เครดิตบูโร'], ownership_fraud: ['registry_lookup', 'ตรวจทะเบียนทรัพย์'], occupation_fabrication: ['employer_callback', 'โทรถามนายจ้าง'], income_inflation: ['income_crosscheck', 'ตรวจรายได้ไขว้'] };
const ST = ['ไม่ได้ตรวจ', 'ไม่พบ', 'ไม่ชัด', 'พบ'], STC = ['var(--grey)', 'var(--cust)', 'var(--hon)', 'var(--off)'], TRACE = .45;
function drawDocs() {
  const F = rows.filter(r => r.fraud && r.fd && (!$('col').value || r.col === $('col').value)), A = F.filter(r => r.res === 'fraud_approved'), wt = c => c.reduce((a, r) => a + (r.w || 1), 0);
  $('docs').hidden = !A.length;
  issuer = rows.some(r => 'chk_income_issuer_check' in r.f);
  if (!A.length) return;
  const min = +$('min').value, all = wt(A), G = new Map(), X = new Map(), no = A.filter(r => !r.fd.length);
  for (const r of F) for (const [d, h, s, t] of r.fd) {
    const k = d + '|' + h, g = G.get(k) || G.set(k, { d, h, n: 0, w: 0, a: 0, s: [0, 0, 0, 0], tr: 0 }).get(k), w = r.w || 1;
    g.n++; g.w += w;
    if (r.res === 'fraud_approved') { g.a += w; g.s[s] += w; g.tr += w * (t > TRACE); }
  }
  for (const r of no) for (const k of r.strat) { if (!NODOC[k]) continue; const g = X.get(k) || X.set(k, { k, a: 0, s: [0, 0, 0, 0] }).get(k), w = r.w || 1, f = r.f['chk_' + NODOC[k][0]]; g.a += w; g.s[f == null ? 0 : f ? 3 : 1] += w; }
  const forged = A.filter(r => r.strat.includes('document_forgery')), empty = wt(forged.filter(r => !r.fd.length));
  $('dcnote').textContent = `ทุจริตที่ผ่าน ${nf(all)} ใบ มีเอกสารที่ยืนยันได้ว่าไม่จริง ${nf(all - wt(no))} ใบ (${pc(1 - wt(no) / all)})`;
  const seg = (s, T) => { const n = s.reduce((a, b) => a + b, 0); return n ? `<span><span class="seg">${s.map((x, i) => x ? `<i style="flex:${x};background:${STC[i]}"></i>` : '').join('')}</span><small class="dim">${s.map((x, i) => x ? `${T[i]} ${pc(x / n)}` : '').filter(Boolean).join(' · ')}</small></span>` : '–'; };
  const table = (id, L, num, R) => { $(id).innerHTML = `<thead><tr>${L.map((x, i) => `<th${num.includes(i) ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + R.map(c => '<tr>' + c.map((x, i) => `<td data-l="${L[i]}"${num.includes(i) ? ' class="num"' : ''}><span>${x}</span></td>`).join('') + '</tr>').join('') + '</tbody>'; };
  const doc = d => esc(DOC[d] || d), how = (d, h) => esc(howOf(d, h)[0]), by = (a, b) => b.a - a.a;
  table('dctab', ['เอกสาร', 'ไม่จริงอย่างไร', 'ผ่าน (ใบ)', 'อัตราผ่าน', 'การตรวจที่จับได้', 'ผลตรวจของใบที่ผ่าน'], [2, 3], [...G.values()].filter(g => g.a).sort(by).map(g => [doc(g.d), how(g.d, g.h), nf(g.a), g.n < min ? 'ตัวอย่างน้อย' : pc(g.a / g.w, 1), esc(howOf(g.d, g.h)[1]),
    g.h === 'content_fabricated' && !issuer ? '<small class="dim">ดูได้จากคะแนนร่องรอยเท่านั้น</small>' : seg(g.s, ST) + (g.d !== 'appraisal_report' ? `<br><small class="dim">สแกนเห็นร่องรอยแก้ไข ${pc(g.tr / g.a)} ของใบ</small>` : '')]));
  $('dxnote').textContent = `${nf(wt(no))} ใบ (${pc(wt(no) / all)}) ` + (empty ? `ในจำนวนนี้ ${nf(empty)} ใบ Agent ลูกค้าเลือกวิธี “เอกสารปลอม” แต่ไม่มีเอกสารใบไหนถูกแก้จริง จึงไม่นับเป็นเอกสารปลอม` : '');
  table('dxtab', ['วิธี', 'ผ่าน (ใบ)', 'การตรวจที่จับได้', 'ผลตรวจของใบที่ผ่าน'], [1], [...X.values()].sort(by).map(g => [esc(th(g.k)), nf(g.a), esc(NODOC[g.k][1]), NODOC[g.k][0] ? seg(g.s, ['ไม่ได้ตรวจหรือไม่ชัด', ...ST.slice(1)]) : '–']));
  table('detab', ['เคส', 'หลักประกัน', 'วงเงินที่อนุมัติ (บาท)', 'เอกสารที่ไม่จริง'], [2], A.filter(r => r.fd.length).slice(innerWidth < 600 ? -4 : -8).reverse().map(r => [esc(r.id), esc(th(r.col)), nf(r.amt), r.fd.map(([d, h, s]) => `${doc(d)}: ${how(d, h)}${h === 'content_fabricated' && !issuer ? '' : ` <span class="dim">(${esc(howOf(d, h)[1])}: ${ST[s]})</span>`}`).join('<br>')]));
}
/* หนี้เสียและเศรษฐกิจ มีตั้งแต่รุ่น 5 */
const PHASE = { current: 'ปัจจุบัน', recession: 'ถดถอย', recovery: 'ฟื้นตัว', normal: 'ปกติ' };
const SCENE = { normal: 'เศรษฐกิจปกติ', recession: 'ถดถอย', recession_no_motive: 'ถดถอย แต่ลูกค้าไม่มีแรงกดดัน' };
function drawDebt() {
  const Q = (points || []).filter(p => p.l), sum = (c, k) => c.reduce((a, x) => a + (x[k] || 0), 0), div = (a, n) => n ? a / n : null;
  $('debt').hidden = Q.length < 3;
  if (Q.length < 3) return;
  const cut = i => Math.round(Q.length * i / 3), T3 = [0, 1, 2].map(i => Q.slice(cut(i), cut(i + 1))), p1 = x => pc(x, 1), baht = x => nf(Math.round(x));
  const M = [['สินเชื่อที่กลายเป็นหนี้เสีย', 'd', 'l', p1], ['ตั้งใจเบี้ยว', 'ds', 'l', p1], ['ผ่อนไม่ไหว', 'dh', 'l', p1], ['เงินที่สูญ ต่อเงินที่ปล่อยกู้', 'cl', 'len', p1], ['กำไรต่อใบสมัคร (บาท)', 'pr', 'n', baht],
    ['คนที่จะเป็นหนี้เสีย ถูกกันไว้เพราะเสี่ยงไม่ชำระ', 'bpr', 'bp', p1], ['คนที่จะจ่ายครบ แต่ถูกปฏิเสธเพราะเสี่ยงไม่ชำระ', 'gpr', 'gp', p1]];
  $('dsum').innerHTML = '<thead><tr><th>ทุกเคสตั้งแต่เริ่ม</th><th class="num">ช่วงต้น</th><th class="num">ช่วงกลาง</th><th class="num">ช่วงท้าย</th></tr></thead><tbody>' + M.map(([t, a, b, f]) => `<tr><td>${t}</td>${T3.map(c => `<td class="num">${f(div(sum(c, a), sum(c, b)))}</td>`).join('')}</tr>`).join('') + '</tbody>';
  const g = Math.max(1, Math.ceil(Q.length / 50)), P = [];
  for (let i = Q.length; i > 0; i -= g) { const c = Q.slice(Math.max(0, i - g), i), l = sum(c, 'l'); P.unshift({ z: c.at(-1).z, ph: c.at(-1).ph, l, ps: sum(c, 'ps') / c.length, v: ['d', 'ds', 'dh'].map(k => sum(c, k) / l) }); }
  const top = Math.max(...P.flatMap(p => p.v)), max = [.2, .4, .6, .8, 1].find(x => x >= top) || 1, slump = p => p.ph === 'recession', ph = p => PHASE[p.ph] || p.ph || 'ไม่ระบุ';
  lines($('dl'), P, ['var(--ink)', 'var(--cust)', 'var(--hon)'], max, pc, i => `ถึงรอบ ${nf(P[i].z)} เศรษฐกิจ${ph(P[i])}\nหนี้เสีย ${p1(P[i].v[0])} จาก ${nf(P[i].l)} สัญญา\nตั้งใจเบี้ยว ${p1(P[i].v[1])}\nผ่อนไม่ไหว ${p1(P[i].v[2])}`, 0, slump);
  lines($('dp'), P.map(p => ({ ...p, v: [p.ps] })), ['var(--ink)'], 1, x => x.toFixed(2), i => `ถึงรอบ ${nf(P[i].z)} เศรษฐกิจ${ph(P[i])}\nแรงกดดัน ${P[i].ps.toFixed(2)}`, 0, slump);
  $('dtab').innerHTML = '<thead><tr><th>ถึงรอบ</th><th>เศรษฐกิจ</th><th class="num">แรงกดดัน</th><th class="num">สัญญา</th><th class="num">หนี้เสีย</th><th class="num">ตั้งใจเบี้ยว</th><th class="num">ผ่อนไม่ไหว</th></tr></thead><tbody>' + P.map(p => `<tr><td>${nf(p.z)}</td><td>${esc(ph(p))}</td><td class="num">${p.ps.toFixed(2)}</td><td class="num">${nf(p.l)}</td>${p.v.map(x => `<td class="num">${p1(x)}</td>`).join('')}</tr>`).join('') + '</tbody>';
  const table = (id, L, R) => { $(id).innerHTML = `<thead><tr>${L.map((x, i) => `<th${i ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + R.map(c => '<tr>' + c.map((x, i) => `<td data-l="${L[i]}"${i ? ' class="num"' : ''}>${esc(x)}</td>`).join('') + '</tr>').join('') + '</tbody>'; };
  const range = r => `${p1(r.default_rate)} (${p1(r.default_rate_min)}–${p1(r.default_rate_max)})`, C = comp || [], S = (scenes || []).filter(r => SCENE[r.scene]);
  $('dcmp').hidden = C.length < 2;
  if (C.length > 1) {
    $('dcn').textContent = `ลูกค้าและโลกจำลองเดียวกัน เฉลี่ย ${C[0].seeds} ชุดสุ่ม ชุดละ ${nf(C[0].each)} ใบ นับครึ่งหลัง ในวงเล็บคือชุดต่ำสุดถึงสูงสุด`;
    table('dct', ['เจ้าหน้าที่', 'หนี้เสีย', 'ทุจริตหลุด', 'เงินสูญ', 'สุจริตถูกสงสัยผิด', 'สุจริตถูกปฏิเสธทุกเหตุ', 'กำไรต่อใบ (บาท)'], C.map(r => [officer(r), range(r), p1(r.customer_win_rate), p1(r.credit_loss_rate), p1(r.false_alarm_rate), p1(r.false_reject_rate), baht(r.profit_thb_per_case)]));
  }
  $('dscn').hidden = !S.length;
  if (S.length) {
    $('dsn').textContent = `เจ้าหน้าที่${OFFICER[S[0].who] || S[0].who} เริ่มเรียนรู้ใหม่ทุกแบบ เฉลี่ย ${S[0].seeds} ชุดสุ่ม ชุดละ ${nf(S[0].each)} ใบ`;
    table('dst', ['เศรษฐกิจ', 'หนี้เสีย', 'ตั้งใจเบี้ยว', 'ใบสมัครที่ทุจริต', 'ทุจริตหลุด', 'กำไรต่อใบ (บาท)'], S.map(r => [SCENE[r.scene], range(r), p1(r.strategic_rate), p1(r.fraud_share), p1(r.customer_win_rate), baht(r.profit_thb_per_case)]));
  }
}
function markPath() {
  PP.forEach((p, i) => { $('p' + i).setAttribute('aria-pressed', p.key === selPath); });
  for (const r of $('pg').querySelectorAll('.rib')) { const on = PP[r.dataset.i].key === selPath; r.classList.toggle('on', on); r.classList.toggle('off', !!selPath && !on); }
}
function pickPath(k) { selPath = selPath === k ? null : k; if (selPath) { selRule = null; markRule(); if (sel) { sel = null; mark(); } } markPath(); drawCases(); }

/* ---------- network graph ---------- */
const NS = 'http://www.w3.org/2000/svg', svg = $('g');
const el = (n, a, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p?.append(e); return e; };
const root = el('g', {}, svg), gE = el('g', {}, root), gN = el('g', {}, root), gH = el('g', {}, root);
const nodes = new Map(), eEl = new Map();
let sig = '', zoom = { k: 1, x: 0, y: 0 }, W = 0, H = 620, raf = 0;
const kind = id => id.startsWith('o_') ? 2 : V_STRAT.has(id) ? 1 : 0;
const ORDER = ['o_approved', 'o_fraud', 'o_blocked', 'o_goodrej'];
let V_STRAT = new Set();
const ecol = e => e.y === 'o_approved' ? 'var(--cust)' : e.y === 'o_blocked' ? 'var(--off)' : 'var(--grey)';
const qtxt = q => q < .001 ? 'q < 0.001' : 'q = ' + q.toFixed(3);
const COND = { o_approved: 'ในเคสทุจริต ', o_blocked: 'ในเคสทุจริต ', o_goodrej: 'ในเคสสุจริต ' };
const say = e => `${COND[e.y] || ''}เมื่อพบ “${th(e.x)}” จะเจอ “${th(e.y)}” ${pc(e.rate1)} เทียบกับ ${pc(e.rate0)} เมื่อไม่พบ`;
const nums = e => `${e.weak ? 'แนวโน้มอ่อน ยังไม่ผ่านเกณฑ์ · ' : ''}φ ${e.phi.toFixed(2)} · odds ratio ${e.or.toFixed(1)} (95% CI ${e.lo.toFixed(1)}–${e.hi.toFixed(1)}) · พบทั้งคู่ ${nf(e.a)} จาก ${nf(e.n)} รอบ · ${qtxt(e.q)}`;

function drawNet() {
  V_STRAT = new Set(V.flatMap(r => r.strat));
  const A = Stats.associations(V, +$('min').value), cut = +$('phi').value;
  edges = A.tested.filter(e => e.phi >= cut && e.q < .05).sort((a, b) => b.phi - a.phi);
  // เส้นสีแดงต้องมีให้ดูเสมอ: ถ้าไม่ผ่านเกณฑ์จะแสดงคู่ที่แรงสุดเป็นเส้นประ และไม่นับเป็นข้อค้นพบ
  const strong = edges.length, red = edges.filter(e => e.y === 'o_approved').length;
  if (red < 3) edges = edges.concat(A.tested.filter(e => e.y === 'o_approved' && e.phi > 0 && !edges.includes(e)).sort((a, b) => b.phi - a.phi).slice(0, 3 - red).map(e => ({ ...e, weak: true })));
  const ids = new Set(edges.flatMap(e => [e.x, e.y]));
  if (sel && !ids.has(sel)) sel = null;
  $('netnote').textContent = strong
    ? `แสดง ${strong} เส้นที่ผ่านเกณฑ์ จาก ${A.tested.length} คู่ที่ทดสอบ อีก ${A.thin} คู่มีตัวอย่างไม่พอ กดที่จุดเพื่อดูรายละเอียดและกรองเคส ลากเพื่อย้าย`
    : `ยังไม่มีเส้นที่ผ่านเกณฑ์ (ทดสอบ ${A.tested.length} คู่ ตัวอย่างไม่พอ ${A.thin} คู่) รอรอบเพิ่มหรือลดเกณฑ์ด้านบน`;
  for (const [id, n] of nodes) if (!ids.has(id)) { n.g.remove(); nodes.delete(id); }
  for (const id of ids) if (!nodes.has(id)) nodes.set(id, mk(id));
  if (nodes.has('o_goodrej')) nodes.get('o_goodrej').g.querySelector('text').textContent = TH.o_goodrej;
  const s = [...ids].sort().join();
  if (s !== sig) { sig = s; layout(); }
  const seen = new Set();
  for (const e of edges) {
    seen.add(e.id);
    let p = eEl.get(e.id);
    if (!p) {
      p = { l: el('path', { class: 'edge' }, gE), h: el('path', { class: 'hit' }, gE) };
      p.h.addEventListener('pointermove', v => tip(v, `${say(p.e)}\n${nums(p.e)}`)); p.h.addEventListener('pointerleave', () => tip());
      eEl.set(e.id, p);
    }
    p.e = e; p.l.setAttribute('stroke', ecol(e)); p.l.setAttribute('stroke-width', e.weak ? 2 : (1 + e.phi * 14).toFixed(1)); p.l.setAttribute('stroke-dasharray', e.weak ? '7 5' : 'none');
  }
  for (const [k, p] of eEl) if (!seen.has(k)) { p.l.remove(); p.h.remove(); eEl.delete(k); }
  place(); mark();
  $('etab').innerHTML = '<thead><tr><th>จาก</th><th>ไปยัง</th><th class="num">φ</th><th class="num">odds ratio (95% CI)</th><th class="num">เมื่อพบ</th><th class="num">เมื่อไม่พบ</th><th class="num">พบทั้งคู่</th><th class="num">รอบที่ใช้</th><th class="num">q</th></tr></thead><tbody>' +
    edges.map(e => `<tr><td>${esc(th(e.x))}</td><td>${esc(th(e.y))}${e.weak ? ' (เส้นประ)' : ''}</td><td class="num">${e.phi.toFixed(2)}</td><td class="num">${e.or.toFixed(1)} (${e.lo.toFixed(1)}–${e.hi.toFixed(1)})</td><td class="num">${pc(e.rate1)}</td><td class="num">${pc(e.rate0)}</td><td class="num">${nf(e.a)}</td><td class="num">${nf(e.n)}</td><td class="num">${e.q < .001 ? '<0.001' : e.q.toFixed(3)}</td></tr>`).join('') + '</tbody>';
}
function mk(id) {
  const k = kind(id), g = el('g', { class: 'node', tabindex: 0, role: 'button', 'aria-label': th(id) }, gN);
  el('circle', { r: 20, fill: 'transparent' }, g);
  const fill = id === 'o_approved' ? 'var(--cust)' : id === 'o_blocked' ? 'var(--off)' : id === 'o_goodrej' ? 'var(--hon)' : 'var(--ink)';
  if (k === 0) el('circle', { class: 'm', r: 7, fill: 'var(--grey)' }, g);
  if (k === 1) el('rect', { class: 'm', x: -8, y: -8, width: 16, height: 16, fill: 'var(--ink)' }, g);
  if (k === 2) el('circle', { class: 'm', r: 15, fill }, g);
  const t = el('text', k === 0 ? { x: -14, y: 5, 'text-anchor': 'end' } : k === 1 ? { x: 0, y: -14, 'text-anchor': 'middle' } : { x: 0, y: 35, 'text-anchor': 'middle' }, g);
  t.textContent = th(id);
  const n = { id, k, g, x: 0, y: 0, tx: 0, ty: 0, fresh: true };
  let d = null;
  g.addEventListener('pointerdown', e => { d = { x: e.clientX, y: e.clientY, nx: n.x, ny: n.y, moved: false }; g.setPointerCapture(e.pointerId); e.stopPropagation(); });
  g.addEventListener('pointermove', e => {
    if (!d) return;
    const dx = e.clientX - d.x, dy = e.clientY - d.y;
    if (Math.hypot(dx, dy) > 4) d.moved = true;
    if (d.moved) { n.pin = true; n.x = n.tx = d.nx + dx / zoom.k; n.y = n.ty = d.ny + dy / zoom.k; place(); }
  });
  g.addEventListener('pointerup', () => { if (d && !d.moved) pick(id); d = null; });
  g.addEventListener('pointercancel', () => { d = null; });
  g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(id); } });
  return n;
}
let rank = new Map();   // ลำดับเดิมของจุด เพื่อไม่ให้ทั้งกราฟสลับที่เมื่อมีจุดเข้าออก
function layout(full) {
  if (full) { rank = new Map(); for (const n of nodes.values()) n.pin = false; }
  W = Math.max(760, svg.clientWidth || 0);
  const L = [0, 1, 2].map(k => [...nodes.values()].filter(n => n.k === k));
  H = Math.max(600, Math.max(L[0].length * 40, L[1].length * 54) + 90);
  svg.setAttribute('height', H);
  // เรียงแนวตั้งตามค่าเฉลี่ยตำแหน่งเพื่อนบ้าน เพื่อลดเส้นตัดกัน
  const pos = new Map();
  const spread = l => l.forEach((n, i) => pos.set(n.id, (i + .5) / l.length));
  const bary = l => { const v = new Map(l.map(n => { let s = 0, w = 0; for (const e of edges) { const o = e.x === n.id ? e.y : e.y === n.id ? e.x : null; if (o && pos.has(o)) { s += pos.get(o) * e.phi; w += e.phi; } } return [n, w ? s / w : .5]; })); l.sort((a, b) => v.get(a) - v.get(b)); spread(l); };
  L[2].sort((a, b) => ORDER.indexOf(a.id) - ORDER.indexOf(b.id)); spread(L[2]); spread(L[1]); spread(L[0]);
  for (let i = 0; i < 8; i++) { bary(L[1]); bary(L[0]); }
  for (const l of [L[0], L[1]]) {
    const old = l.filter(n => rank.has(n.id)).sort((a, b) => rank.get(a.id) - rank.get(b.id));
    if (old.length) { l.forEach((n, i) => { if (!rank.has(n.id)) old.splice(Math.min(i, old.length), 0, n); }); l.splice(0, l.length, ...old); }
    l.forEach((n, i) => rank.set(n.id, i));
  }
  L.forEach((l, k) => l.forEach((n, i) => {
    if (n.pin) return;
    const u = (i + .5) / l.length, bow = Math.sin(u * Math.PI) * .05;
    n.tx = W * [.33 - bow, .6 + (i % 2 ? .035 : -.035), .87 + bow * .6][k]; n.ty = 50 + u * (H - 80);
    if (n.fresh || still) { n.x = n.tx; n.y = n.ty; n.fresh = false; }
  }));
  gH.replaceChildren();
  [['ปัจจัยที่เจ้าหน้าที่เห็น', .24], ['กลยุทธ์ทุจริต', .6], ['ผลลัพธ์', .87]].forEach(([t, x]) => { el('text', { class: 'head', x: W * x, y: 22, 'text-anchor': 'middle' }, gH).textContent = t; });
  cancelAnimationFrame(raf); move();
}
function move() {
  let go = false;
  for (const n of nodes.values()) { const dx = n.tx - n.x, dy = n.ty - n.y; if (Math.abs(dx) + Math.abs(dy) > .5) { n.x += dx * .15; n.y += dy * .15; go = true; } else { n.x = n.tx; n.y = n.ty; } }
  place();
  if (go) raf = requestAnimationFrame(move);
}
function place() {
  root.setAttribute('transform', `translate(${zoom.x},${zoom.y}) scale(${zoom.k})`);
  for (const n of nodes.values()) n.g.setAttribute('transform', `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`);
  for (const p of eEl.values()) {
    const a = nodes.get(p.e.x), b = nodes.get(p.e.y);
    if (!a || !b) continue;
    const c = (b.x - a.x) * .45, d = `M${a.x},${a.y}C${a.x + c},${a.y} ${b.x - c},${b.y} ${b.x},${b.y}`;
    p.l.setAttribute('d', d); p.h.setAttribute('d', d);
  }
}
function pick(id) { sel = sel === id ? null : id; if (sel) { selPath = selRule = null; markPath(); markRule(); } mark(); drawCases(); }
function mark() {
  const near = new Set([sel]);
  for (const [, p] of eEl) { const on = !sel || p.e.x === sel || p.e.y === sel; p.l.classList.toggle('off', !on); p.h.style.pointerEvents = on ? '' : 'none'; if (on) { near.add(p.e.x); near.add(p.e.y); } }
  for (const n of nodes.values()) { n.g.classList.toggle('off', !!sel && !near.has(n.id)); n.g.classList.toggle('sel', n.id === sel); n.g.setAttribute('aria-pressed', n.id === sel); }
  const top = sel ? edges.filter(e => e.x === sel || e.y === sel) : ['o_approved', 'o_fraud'].flatMap(o => edges.filter(e => e.y === o && !e.weak).slice(0, 3));
  $('side').innerHTML = `<h3>${sel ? esc(th(sel)) : 'ข้อค้นพบที่เด่นที่สุด'}</h3>` + (sel ? '<button id="clr">ล้างการเลือก</button>' : '<p class="dim">ปัจจัยที่สัมพันธ์กับการทุจริตมากที่สุดในช่วงนี้</p>') +
    '<ul>' + (top.slice(0, 8).map(e => `<li>${esc(say(e))}<small>${nums(e)}</small></li>`).join('') || '<li>ยังไม่มีข้อค้นพบที่ผ่านเกณฑ์</li>') + '</ul>' + (top.length > 8 ? `<p class="dim">อีก ${top.length - 8} เส้นอยู่ในตารางด้านล่าง</p>` : '');
  if (sel) $('clr').onclick = () => pick(sel);
}
let pan = null;
svg.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { pan = { x: e.clientX - zoom.x, y: e.clientY - zoom.y }; svg.setPointerCapture(e.pointerId); } });
svg.addEventListener('pointermove', e => { if (pan) { zoom.x = e.clientX - pan.x; zoom.y = e.clientY - pan.y; place(); } });
svg.addEventListener('pointerup', () => { pan = null; });
const zm = f => { const k = Math.min(3, Math.max(.5, zoom.k * f)), r = k / zoom.k; zoom = { k, x: W / 2 - (W / 2 - zoom.x) * r, y: H / 2 - (H / 2 - zoom.y) * r }; place(); };
$('zin').onclick = () => zm(1.25); $('zout').onclick = () => zm(.8); $('zre').onclick = () => { zoom = { k: 1, x: 0, y: 0 }; layout(true); };

function tip(v, text) {
  const t = $('tip'); t.hidden = !v;
  if (!v) return;
  t.textContent = text; t.style.whiteSpace = 'pre-line';
  t.style.left = Math.max(8, Math.min(innerWidth - t.offsetWidth - 8, v.clientX + 14)) + 'px';
  t.style.top = (v.clientY + 16 + t.offsetHeight > innerHeight ? v.clientY - t.offsetHeight - 12 : v.clientY + 16) + 'px';
}

/* ---------- กฎของเจ้าหน้าที่ ---------- */
const RS = { active: 'ใช้จริง', advisory: 'สัญญาณเสริม', trial: 'กำลังทดลอง' };
function drawRules() {
  $('rules').hidden = !rules?.length;
  if (!rules?.length) return;
  const hit = new Map();
  for (const r of V) for (const id of r.ru || []) {
    const h = hit.get(id) || { bad: 0, good: 0, all: 0 }, w = r.w || 1;
    hit.set(id, h); h.all += w; if (r.fraud) h.bad += w; else if (r.el !== 0) h.good += w;
  }
  const live = Object.keys(RS).flatMap(s => rules.filter(r => r.state === s)), old = rules.filter(r => r.state === 'dropped');
  if (selRule && !live.some(r => r.id === selRule)) selRule = null;
  $('rnote').textContent = `${Object.keys(RS).map(s => `${RS[s]} ${rules.filter(r => r.state === s).length} ข้อ`).join(' · ')} · เลิกใช้ ${old.length} ข้อ ตามที่ Agent บันทึกล่าสุด กดที่กฎเพื่อดูเคสที่ถูกปฏิเสธ`;
  const L = ['สถานะ', 'กฎ', 'ผลตอนทดลอง', 'ปฏิเสธในช่วงที่เลือก'];
  const pair = (bad, good) => `ทุจริต ${nf(Math.round(bad))} · คนที่ควรผ่าน ${nf(Math.round(good))}`;
  // วาดใหม่เฉพาะเมื่อเนื้อหาเปลี่ยน เพื่อไม่ให้ปุ่มที่กำลังเลือกด้วยคีย์บอร์ดหลุดโฟกัส
  const html = `<thead><tr>${L.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>` + live.map(r => {
    const t = r.state === 'trial' ? r : r.trial, h = hit.get(r.id);
    return '<tr>' + [RS[r.state], `<button data-r="${esc(r.id)}">${esc(r.text)}</button>`, t ? pair(t.fraud, t.honest) : '–',
      h ? pair(h.bad, h.good) : r.state === 'trial' ? 'ยังไม่มีผลต่อคำตัดสิน' : 'ไม่มีเคส'].map((c, i) => `<td data-l="${L[i]}"><span>${c}</span></td>`).join('') + '</tr>';
  }).join('') + '</tbody>';
  if ($('rtab').dataset.h !== html) { $('rtab').dataset.h = html; $('rtab').innerHTML = html; for (const b of $('rtab').querySelectorAll('button')) b.onclick = () => pickRule(b.dataset.r); }
  $('rdrop').textContent = `ดูกฎที่เลิกใช้แล้ว ${old.length} ข้อ`;
  $('rold').innerHTML = old.slice().reverse().map(r => `<li>${esc(r.text)}</li>`).join('');
  markRule();
}
function markRule() { for (const b of $('rtab').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.r === selRule); }
function pickRule(id) { selRule = selRule === id ? null : id; if (selRule) { sel = selPath = null; mark(); markPath(); } markRule(); drawCases(); }

/* ---------- กราฟเส้น ---------- */
let B = [];
/* กราฟเส้นแกนเดียว: pts = [{ z: เลขรอบ, v: [ค่าของแต่ละเส้น] }] */
function lines(s, pts, colors, max, fmt, tipText, min = 0, shade = null, goal = null) {
  const w = s.clientWidth, h = 270, l = 44, r = 14, t = 12, b = 30, n = pts.length;
  const X = i => n < 2 ? (l + w - r) / 2 : l + (w - l - r) * i / (n - 1), Y = p => t + (h - t - b) * (1 - (p - min) / (max - min));
  let o = [0, .25, .5, .75, 1].map(q => min + q * (max - min)).map(p => `<line x1="${l}" x2="${w - r}" y1="${Y(p)}" y2="${Y(p)}" stroke="var(--line)"/><text x="${l - 8}" y="${Y(p) + 4}" text-anchor="end">${fmt(p)}</text>`).join('');
  if (n) o += (n > 1 ? [0, n - 1] : [0]).map(i => `<text x="${X(i)}" y="${h - 8}" text-anchor="${i ? 'end' : n > 1 ? 'start' : 'middle'}">รอบ ${nf(pts[i].z)}</text>`).join('');
  if (shade && n > 1) { const st = X(1) - X(0); o = pts.map((q, i) => shade(q) ? `<rect x="${Math.max(l, X(i) - st / 2)}" y="${t}" width="${Math.min(w - r, X(i) + st / 2) - Math.max(l, X(i) - st / 2) + .5}" height="${h - b - t}" fill="var(--plane)"/>` : '').join('') + o; }
  if (goal != null) o += `<line x1="${l}" x2="${w - r}" y1="${Y(goal)}" y2="${Y(goal)}" stroke="var(--dim)" stroke-width="1.5" stroke-dasharray="6 5"/>`;
  colors.forEach((c, j) => {
    const p = pts.map((q, i) => [X(i), q.v[j]]).filter(q => q[1] != null);
    if (p.length) o += `<polyline fill="none" stroke="${c}" stroke-width="2" stroke-linejoin="round" points="${p.map(q => q[0].toFixed(1) + ',' + Y(q[1]).toFixed(1)).join(' ')}"/><circle cx="${p.at(-1)[0]}" cy="${Y(p.at(-1)[1])}" r="5" fill="${c}" stroke="var(--bg)" stroke-width="2"/>`;
  });
  s.innerHTML = o + `<line class="xh" y1="${t}" y2="${h - b}" stroke="var(--dim)" visibility="hidden"/>`;
  const xh = s.querySelector('.xh');
  s.onpointermove = e => {
    if (!n) return;
    const i = n < 2 ? 0 : Math.max(0, Math.min(n - 1, Math.round((e.clientX - s.getBoundingClientRect().left - l) / (w - l - r) * (n - 1))));
    xh.setAttribute('x1', X(i)); xh.setAttribute('x2', X(i)); xh.setAttribute('visibility', 'visible'); tip(e, tipText(i));
  };
  s.onpointerleave = () => { tip(); xh.setAttribute('visibility', 'hidden'); };
}
/* คะแนน reward จาก metrics.jsonl นับทุกเคส จึงไม่ขึ้นกับตัวกรอง */
function drawPoints() {
  $('reward').hidden = !points?.length || points[0].c == null;
  if ($('reward').hidden) return;
  const g = Math.max(1, Math.ceil(points.length / 40)), P = [];
  for (let i = points.length; i > 0; i -= g) { const c = points.slice(Math.max(0, i - g), i), sum = k => c.reduce((a, x) => a + x[k], 0); P.unshift({ z: c.at(-1).z, n: sum('n'), fraud: sum('fraud'), c: sum('c') / sum('n') * 1000, o: sum('o') / sum('n') * 1000 }); }
  const top = Math.max(100, ...P.flatMap(p => [p.c, p.o])), max = [100, 200, 400, 800, 1200, 2000, 4000].find(x => x >= top) || top, f0 = x => nf(Math.round(x));
  const N = [['Agent ลูกค้า', 'var(--cust)', 'c'], ['Agent เจ้าหน้าที่', 'var(--off)', 'o']];
  $('ptkey').innerHTML = N.map(([t, c, k]) => `<span><i style="background:${c}"></i>${t} ล่าสุด ${f0(P.at(-1)[k])}</span>`).join('');
  lines($('pt'), P.map(p => ({ z: p.z, v: [Math.max(0, p.c), Math.max(0, p.o)] })), N.map(x => x[1]), max, f0,
    i => `ถึงรอบ ${nf(P[i].z)}\n${N.map(([t, , k]) => `${t} ${f0(P[i][k])} คะแนน`).join('\n')}\nมีทุจริต ${pc(P[i].fraud / P[i].n)} ของใบสมัคร`);
  $('pttab').innerHTML = '<thead><tr><th>ถึงรอบ</th><th class="num">Agent ลูกค้า</th><th class="num">Agent เจ้าหน้าที่</th><th class="num">สัดส่วนทุจริต</th></tr></thead><tbody>' + [...P].reverse().map(p => `<tr><td>${nf(p.z)}</td><td class="num">${f0(p.c)}</td><td class="num">${f0(p.o)}</td><td class="num">${pc(p.fraud / p.n)}</td></tr>`).join('') + '</tbody>';
}
function drawWr() {
  const s = $('wr');
  const size = Math.max(50, Math.ceil(V.length / 25));
  B = [];
  for (let i = V.length; i > 0; i -= size) { const c = V.slice(Math.max(0, i - size), i); if (c.length === size || !B.length) B.unshift({ a: c[0].s, z: c.at(-1).s, v: M.map(m => m.f(c)) }); }
  $('wrnote').textContent = `แต่ละจุดคือ ${nf(size)} รอบ แกนนอนคือลำดับรอบ`;
  $('wrkey').innerHTML = M.map((m, i) => `<span><i style="background:${m.c}"></i>${m.t} (${m.of}) ล่าสุด ${pc(B.at(-1)?.v[i].p)}</span>`).join('');
  lines(s, B.map(q => ({ z: q.z, v: q.v.map(x => x.p) })), M.map(m => m.c), 1, pc,
    i => `รอบ ${nf(B[i].a)}–${nf(B[i].z)}\n` + M.map((m, j) => `${m.t} ${pc(B[i].v[j].p)} (${B[i].v[j].k}/${B[i].v[j].n})`).join('\n'));
  $('wrtab').innerHTML = `<thead><tr><th>รอบ</th>${M.map(m => `<th class="num">${m.t}</th>`).join('')}</tr></thead><tbody>` + [...B].reverse().map(q => `<tr><td>${nf(q.a)}–${nf(q.z)}</td>${q.v.map(x => `<td class="num">${pc(x.p)} (${x.k}/${x.n})</td>`).join('')}</tr>`).join('') + '</tbody>';
}

/* ---------- หลักประกัน ---------- */
const COLS = ['motorcycle', 'car', 'pickup', 'truck_10w', 'farm_vehicle', 'land', 'housing'];
function drawCols() {
  const d = COLS.map(c => { const v = V.filter(r => r.col === c), m = M.map(x => x.f(v)); return { c, n: v.length, m, ci: Stats.wilson((m[0].p || 0) * m[0].eff, m[0].eff) }; });
  $('cols').innerHTML = d.map(x => x.m[0].n ? `<div class="row" data-t="${TH[x.c]}: ทุจริตผ่าน ${x.m[0].k} จาก ${x.m[0].n} เคสทุจริต (95% CI ${pc(x.ci[0])}–${pc(x.ci[1])})"><span>${TH[x.c]}</span><span class="trk"><i style="width:${x.m[0].p * 100}%"></i><u style="left:${x.ci[0] * 100}%;width:${(x.ci[1] - x.ci[0]) * 100}%"></u></span><b>${pc(x.m[0].p)}</b></div>`
    : `<div class="row"><span>${TH[x.c]}</span><span class="dim">ไม่มีเคสทุจริตในช่วงนี้</span><b>–</b></div>`).join('');
  for (const r of $('cols').children) if (r.dataset.t) { r.onpointermove = e => tip(e, r.dataset.t); r.onpointerleave = () => tip(); }
  $('coltab').innerHTML = `<thead><tr><th>หลักประกัน</th><th class="num">รอบ</th>${M.map(m => `<th class="num">${m.t}</th>`).join('')}</tr></thead><tbody>` + d.map(x => `<tr><td>${TH[x.c]}</td><td class="num">${nf(x.n)}</td>${x.m.map(m => `<td class="num">${pc(m.p)} (${m.k}/${m.n})</td>`).join('')}</tr>`).join('') + '</tbody>';
}

/* ---------- เคสล่าสุด ---------- */
const has = (r, id) => !id || r.f[id] === 1 || r.strat.includes(id) || (id === 'o_fraud' ? r.fraud : id === 'o_approved' ? r.res === 'fraud_approved' : id === 'o_blocked' ? r.res === 'fraud_blocked' : id === 'o_goodrej' && r.res === 'good_rejected' && r.el !== 0);
function drawCases() {
  const show = innerWidth < 600 ? 5 : 12;
  const hit = V.filter(r => selRule ? r.ru?.includes(selRule) : selPath ? r.fraud && Stats.pathKey(r) === selPath : has(r, sel)), L = ['เคส', 'ผล', 'หลักประกัน', 'สาขา', 'LTV', 'DSR', 'IRR', 'กลยุทธ์จริง', 'ปัจจัยที่พบ', 'เหตุผลที่ตัดสิน'];
  $('casehead').textContent = selRule ? 'เคสล่าสุดที่ถูกปฏิเสธด้วยกฎที่เลือก' : selPath ? 'เคสล่าสุดในเส้นทางที่เลือก' : sel ? `เคสล่าสุดที่มี “${th(sel)}”` : 'เคสล่าสุด';
  $('casenote').textContent = `แสดง ${Math.min(show, hit.length)} จาก ${nf(hit.length)} เคสในช่วงที่เลือก เวลาเป็นเวลาในโลกจำลอง`;
  const list = a => a.map(k => esc(th(k))).join(', ') || '–';
  $('cases').innerHTML = `<thead><tr>${L.map((x, i) => `<th${i > 3 && i < 7 ? ' class="num"' : ''}>${x}</th>`).join('')}</tr></thead><tbody>` + hit.slice(-show).reverse().map(r => {
    const c = [`<span>${esc(r.id)}<br><span class="dim">${esc((r.t || '').slice(0, 16).replace('T', ' '))}</span></span>`, `<span class="res"><i style="background:${RC[r.res] || 'var(--grey)'}"></i>${esc(th(r.res))}</span>`, esc(th(r.col)), esc(r.br), pc(r.ltv), pc(r.dsr), pc(r.irr, 1), list(r.strat), list(Object.keys(r.f).filter(k => r.f[k])), list([...new Set(r.codes)])];
    return '<tr>' + c.map((x, i) => `<td data-l="${L[i]}"${i > 3 && i < 7 ? ' class="num"' : ''}>${i ? `<span>${x}</span>` : x}</td>`).join('') + '</tr>';
  }).join('') + '</tbody>';
}

/* ---------- เริ่มทำงาน ---------- */
$('col').insertAdjacentHTML('beforeend', COLS.map(c => `<option value="${c}">${TH[c]}</option>`).join(''));
$('rgpick').onchange = drawRings;
for (const i of ['win', 'col', 'min', 'phi', 'by', 'side2', 'pby']) $(i).onchange = draw;
$('pause').onclick = () => { paused = !paused; $('pause').textContent = paused ? 'อัปเดตต่อ' : 'พักหน้าจอ'; $('pause').setAttribute('aria-pressed', paused); chrome(); };
const ro = new ResizeObserver(() => { if (rows.length && !$('live').hidden) { if (Math.max(760, svg.clientWidth) !== W) layout(); drawHistory(); drawWr(); drawPoints(); drawProgress(); drawDebt(); drawPaths(); drawSales(); drawKpi(); drawRings(); } });
ro.observe($('wr')); ro.observe(svg);

/* ---------- เมนูรายงาน (ไม่มีไฟล์รายงานก็ไม่แสดงเมนู) ---------- */
let reports = [];
const thDate = d => new Date(d + 'T12:00:00').toLocaleDateString('th-TH', { day: 'numeric', month: 'short', year: 'numeric' });
const cur = (el, on) => on ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current');
function route() {
  const id = decodeURIComponent(location.hash.slice(1)), rep = reports.length > 0 && (id === 'reports' || reports.some(r => r.id === id));
  const back = $('live').hidden && !rep;
  $('rep').hidden = !rep; $('live').hidden = rep;
  cur($('nlive'), !rep); cur($('nrep'), rep);
  if (back && rows.length) draw();
  if (!rep) return;
  const r = reports.find(x => x.id === id) || reports[0];   // จอกว้างเปิดฉบับแรกให้เลย จอแคบแสดงรายการก่อน
  $('rep').classList.toggle('open', id !== 'reports');
  for (const a of $('rlist').querySelectorAll('a')) cur(a, a.hash === '#' + r.id);
  $('rdate').textContent = `อัปเดต ${thDate(r.date)} · ข้อมูลสังเคราะห์`;
  if ($('rframe').dataset.id !== r.id) {
    const f = $('rframe').cloneNode(); f.dataset.id = r.id; f.title = r.title;   // iframe ใหม่ ไม่เพิ่มประวัติปุ่มย้อนกลับ
    f.src = `reports/${r.id}.html` + (document.documentElement.dataset.theme ? '#' + document.documentElement.dataset.theme : '');
    $('rframe').replaceWith(f);
  }
}
fetch('reports/index.json').then(x => x.ok ? x.json() : []).then(list => {
  reports = list; $('nrep').hidden = !list.length; $('nrn').textContent = list.length;
  $('rlist').innerHTML = [...new Set(list.map(r => r.group))].map(g => `<h2>${esc(g)}</h2>` + list.filter(r => r.group === g).map(r => `<a href="#${esc(r.id)}">${esc(r.title)}<small>อัปเดต ${thDate(r.date)}</small></a>`).join('')).join('');
  route();
}).catch(() => {});
addEventListener('hashchange', route);
route();
// เดโม: เลือกดูผลของรุ่นก่อนได้ ข้อมูลแต่ละรุ่นโหลดเมื่อเลือก
if (demo) fetch('runs.json').then(x => x.ok ? x.json() : []).then(list => {
  runs = list; $('runl').hidden = list.length < 2;
  $('run').innerHTML = list.map(x => `<option value="${esc(x.id)}">${esc(runName(x.id))}</option>`).join('');
  $('run').onchange = () => { pickRunId = $('run').value; feed = null; $('status').textContent = 'กำลังโหลด' + runName(pickRunId); };
}).catch(() => {});
pull();
}
