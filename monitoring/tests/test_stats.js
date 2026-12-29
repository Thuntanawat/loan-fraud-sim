// node tests/test_stats.js
const S = require('../web/stats.js'), assert = require('assert');
const near = (a, b, e = 1e-4) => assert(Math.abs(a - b) < e, `${a} != ${b}`);
const p = S.pair(10, 20, 30, 40);
near(p.phi, -200 / Math.sqrt(30 * 70 * 40 * 60)); near(p.p, 0.37296, 1e-3); near(p.rate1, 1 / 3); near(p.minExp, 12);
near(S.erfc(1), 0.157299, 1e-6);
const q = S.bh([.01, .02, .03, .5].map(p => ({ p }))).map(x => x.q);
[.04, .04, .04, .5].forEach((v, i) => near(q[i], v));
const w = S.wilson(5, 10); near(w[0], .2366, 1e-3); near(w[1], .7634, 1e-3);
assert.strictEqual(S.pair(0, 0, 5, 5), null);

let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const mk = link => Array.from({ length: 2000 }, () => {
  const fraud = +(rnd() < .4), s = fraud && rnd() < .5 ? 's1' : 's2', f = {};
  f.linked = +(rnd() < (link && s === 's1' && fraud ? .7 : .2));
  for (let i = 0; i < 12; i++) f['noise' + i] = +(rnd() < .3);
  if (rnd() < .5) f.partial = +(rnd() < .3);
  return { fraud, strat: fraud ? [s] : [], f, res: fraud ? (rnd() < .4 ? 'fraud_approved' : 'fraud_blocked') : 'good_approved' };
});
const sig = r => S.associations(r, 30).tested.filter(e => e.q < .05 && e.phi >= .1);
// ข้อมูลที่ไม่มีความสัมพันธ์จริง: ชุดที่เกิดเส้นหลอกอย่างน้อย 1 เส้นต้องอยู่ราว 5% หรือต่ำกว่า (เผื่อความผันผวนถึง 9%)
let bad = 0; for (let i = 0; i < 200; i++) if (S.associations(mk(false), 30).tested.some(e => e.q < .05)) bad++;
assert(bad / 200 <= .09, 'false edges ' + bad / 200);
const e = sig(mk(true)); assert(e.some(x => x.id === 'linked>s1'));
const part = S.associations(mk(false), 30).tested.find(x => x.id === 'partial>o_fraud');
assert(part.n > 850 && part.n < 1150);   // นับเฉพาะรอบที่ตรวจจริง
assert.strictEqual(S.associations(mk(true).slice(0, 40), 30).tested.length, 0);

// สุ่มเก็บแบบขึ้นกับผล (ทุจริตผ่าน 100%, อื่น ๆ 20%): อัตราต้องใกล้ค่าเต็ม และเส้นหลอกไม่เพิ่มเกินเกณฑ์
const thin = r => r.filter(x => x.res === 'fraud_approved' || rnd() < .2).map(x => x.res === 'fraud_approved' ? x : { ...x, w: 5 });
const full = [].concat(...Array.from({ length: 5 }, () => mk(true)));
const g = (r, id) => S.associations(r, 30).tested.find(e => e.id === id);
near(g(thin(full), 'linked>s1').phi, g(full, 'linked>s1').phi, .06);
near(g(thin(full), 'linked>s1').rate1, g(full, 'linked>s1').rate1, .06);
let badW = 0; for (let i = 0; i < 200; i++) if (S.associations(thin(mk(false)), 30).tested.some(e => e.q < .05)) badW++;
assert(badW / 200 <= .09, 'weighted false edges ' + badW / 200);
// วงเงิน: ยอดเต็มตรงตามที่บวกมือ และเมื่อสุ่มเก็บ ช่วง 95% ต้องครอบยอดจริงราว 95%
const m0 = S.money([{ amt: 100, fraud: 1 }, { amt: 50, fraud: 0, w: 2 }, { amt: 0, fraud: 0 }]);
assert.deepStrictEqual(m0, { amt: 200, amt_fraud: 100, amt_var: 5000 });
const pop = Array.from({ length: 3000 }, () => ({ amt: Math.round(1e5 * Math.exp(2 * rnd())), fraud: 0 })), T = S.money(pop).amt;
let hitM = 0; for (let i = 0; i < 300; i++) { const m = S.money(pop.filter(() => rnd() < .05).map(r => ({ ...r, w: 20 }))); if (Math.abs(m.amt - T) < 1.96 * Math.sqrt(m.amt_var)) hitM++; }
assert(hitM / 300 > .9 && hitM / 300 < .99, 'coverage ' + hitM / 300);
// เส้นทาง: รวมชุดเดียวกัน ไม่นับลักษณะผู้กู้เป็นสัญญาณ อัตราใช้เคสที่ถูกบล็อกเป็นตัวหารด้วย
const fr = (strat, f, res, amt, w) => ({ fraud: 1, strat, f, res, amt, w });
const P = S.paths([fr(['a', 'b'], { new_job: 1, ltv_high: 0 }, 'fraud_approved', 10), fr(['a', 'b'], {}, 'fraud_approved', 20),
  fr(['a', 'b'], {}, 'fraud_blocked', 0, 5), fr(['c'], { ltv_high: 1 }, 'fraud_approved', 900), { fraud: 0, strat: [], f: {}, res: 'good_approved', amt: 5 }], 'n', 8);
assert.deepStrictEqual(P.list.map(p => [p.key, p.n, p.amt, p.all.slipped, p.all.tried]), [['a+b>>fraud_approved', 2, 30, 2, 7], ['c>ltv_high>fraud_approved', 1, 900, 1, 1]]);
assert.deepStrictEqual(P.tot, { n: 3, amt: 930 });
const Pb = S.paths([{ ...fr(['a'], { dsr_high: 1 }, 'fraud_blocked', 0, 5), ask: 10, codes: ['X', 'X', 'Y'] }, fr(['a'], {}, 'fraud_approved', 7)], 'n', 8, 'fraud_blocked');
assert.deepStrictEqual(Pb.list.map(p => [p.key, p.n, p.amt, p.why, p.all.slipped, p.all.tried]), [['a>dsr_high>fraud_blocked', 5, 50, { X: 5, Y: 5 }, 1, 6]]);
// ความก้าวหน้า: ลดชัด, เพิ่มชัด, แทบไม่เปลี่ยน, ตัวอย่างน้อยไม่แสดง
const G = S.progress({ good: [[100, 200], [0, 0], [40, 200]], bad: [[20, 200], [0, 0], [80, 200]], same: [[50, 200], [0, 0], [52, 200]], few: [[5, 10], [0, 0], [0, 10]] }, 30);
assert.deepStrictEqual(G.rows.map(r => [r.key, r.up]), [['good', -1], ['same', 0], ['bad', 1]]); assert.equal(G.thin, 1);
console.log('stats ok, false-edge rate', bad / 200, 'weighted', badW / 200);
