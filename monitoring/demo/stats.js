/* สถิติของ network graph (ไม่มี DOM จึงทดสอบแยกได้)
   phi = ค่าสหสัมพันธ์ของตาราง 2x2, p จาก chi-square 1 df, q จาก Benjamini-Hochberg */
const Stats = (() => {
  function erfc(x) {
    const z = Math.abs(x), t = 1 / (1 + 0.5 * z);
    const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 +
      t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 +
      t * (-0.82215223 + t * 0.17087277)))))))));
    return x >= 0 ? r : 2 - r;
  }
  /* a = มีทั้งคู่, b = มีเฉพาะ A, c = มีเฉพาะ B, d = ไม่มีทั้งคู่
     ถ้าฐานข้อมูลสุ่มเก็บ ช่องเป็นผลรวมน้ำหนัก แล้วย่อให้เหลือขนาดตัวอย่างที่มีผล (Kish) ก่อนคิด p และช่วงความเชื่อมั่น */
  function pair(a, b, c, d) {
    const n = a + b + c + d, r1 = a + b, r0 = c + d, c1 = a + c, c0 = b + d;
    const den = r1 * r0 * c1 * c0;
    if (!den) return null;
    const minExp = Math.min(r1, r0) * Math.min(c1, c0) / n;
    const phi = (a * d - b * c) / Math.sqrt(den);
    const lor = Math.log((a + .5) * (d + .5) / ((b + .5) * (c + .5)));
    const se = Math.sqrt(1 / (a + .5) + 1 / (b + .5) + 1 / (c + .5) + 1 / (d + .5));
    return { a, n, nA: r1, phi, p: erfc(Math.sqrt(n * phi * phi / 2)), minExp,
      or: Math.exp(lor), lo: Math.exp(lor - 1.96 * se), hi: Math.exp(lor + 1.96 * se),
      rate1: a / r1, rate0: c / r0 };
  }
  function bh(list) {
    const s = [...list].sort((x, y) => x.p - y.p);
    let q = 1;
    for (let i = s.length - 1; i >= 0; i--) s[i].q = q = Math.min(q, s[i].p * s.length / (i + 1));
    return list;
  }
  function wilson(k, n) {
    if (!n) return [0, 1];
    const z = 1.96, p = k / n, m = 1 + z * z / n, c = p + z * z / (2 * n);
    const h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n));
    return [Math.max(0, (c - h) / m), Math.min(1, (c + h) / m)];
  }
  const OUT = {
    o_fraud:    { all: () => true,      hit: r => r.fraud === 1 },
    o_approved: { all: r => r.fraud,    hit: r => r.res === 'fraud_approved' },
    o_blocked:  { all: r => r.fraud,    hit: r => r.res === 'fraud_blocked' },
    // ถ้าข้อมูลบอกว่าใครควรผ่าน (el) จะตัดสุจริตที่ไม่ผ่านเกณฑ์อยู่แล้วออก เหลือเฉพาะการปฏิเสธผิดคน
    o_goodrej:  { all: r => !r.fraud && r.el !== 0, hit: r => r.res === 'good_rejected' },
  };
  /* คืนทุกคู่ที่ทดสอบได้: ปัจจัย-กลยุทธ์, ปัจจัย-ผลลัพธ์, กลยุทธ์-ผลลัพธ์ */
  function associations(rounds, minBoth) {
    const feats = new Set(), strats = new Set();
    for (const r of rounds) { for (const k in r.f) feats.add(k); for (const s of r.strat) strats.add(s); }
    const F = [...feats].sort(), S = [...strats].sort(), O = Object.keys(OUT), Y = [...S, ...O], X = [...F, ...S], ny = Y.length;
    // ต่อคู่: น้ำหนัก 4 ช่อง, ผลรวมน้ำหนักกำลังสอง, จำนวนแถวที่พบทั้งคู่, จำนวนแถวที่พบ x, จำนวนแถวที่ใช้
    const C = new Float64Array(X.length * ny * 8), yi = new Int8Array(ny);
    for (const r of rounds) {
      const w = r.w || 1;
      S.forEach((s, j) => { yi[j] = r.strat.includes(s) ? 1 : 0; });
      O.forEach((o, j) => { yi[S.length + j] = OUT[o].all(r) ? (OUT[o].hit(r) ? 1 : 0) : -1; });
      const put = (i, x, from) => {
        for (let j = from; j < ny; j++) {
          const y = yi[j];
          if (y < 0) continue;
          const c = (i * ny + j) * 8;
          C[c + (x ? 0 : 2) + (y ? 0 : 1)] += w; C[c + 4] += w * w; C[c + 5] += x && y; C[c + 6] += x; C[c + 7]++;
        }
      };
      F.forEach((k, i) => { if (k in r.f) put(i, r.f[k], 0); });
      if (r.fraud) S.forEach((s, i) => put(F.length + i, yi[i], S.length));
    }
    const tested = [];
    let thin = 0;
    X.forEach((x, i) => Y.forEach((y, j) => {
      const isS = i >= F.length;
      if (isS && y !== 'o_approved' && y !== 'o_blocked') return;
      const c = C.subarray((i * ny + j) * 8, (i * ny + j) * 8 + 8), sum = c[0] + c[1] + c[2] + c[3];
      const shrink = sum ? sum / c[4] : 0;   // = n_eff / sum, เท่ากับ 1 เมื่อไม่ได้สุ่มเก็บ
      const e = sum ? pair(c[0] * shrink, c[1] * shrink, c[2] * shrink, c[3] * shrink) : null;
      // กรองด้วยขนาดกลุ่มที่มีปัจจัยและค่าคาดหวัง ก่อนดูผล เพื่อไม่เลือกเฉพาะคู่ที่ผลดี
      if (!e || c[6] < minBoth || e.minExp < 5) { thin++; return; }
      tested.push(Object.assign(e, { x, y, id: x + '>' + y, a: c[5], nA: c[6], n: c[7] }));
    }));
    return { tested: bh(tested), thin };
  }
  // ยอดวงเงินที่อนุมัติ (ถ่วงน้ำหนัก) v = ความแปรปรวนจากการสุ่มเก็บ เป็น 0 เมื่อเก็บครบทุกรอบ
  function money(rounds) {
    const m = { amt: 0, amt_fraud: 0, amt_var: 0 };
    for (const r of rounds) { const w = r.w || 1, a = r.amt || 0; m.amt += w * a; m.amt_fraud += w * a * r.fraud; m.amt_var += w * (w - 1) * a * a; }
    return m;
  }
  /* เส้นทางของทุจริตที่จบด้วยผล res: ชุดวิธีที่ใช้ร่วมกัน + ชุดสัญญาณที่เจ้าหน้าที่พบ เรียงตามจำนวน (n) หรือวงเงิน (amt)
     วงเงินของเคสที่ถูกบล็อกคือวงเงินที่ขอ */
  const TRAITS = new Set(['informal_income', 'new_job']);   // ลักษณะผู้กู้ ไม่ใช่สัญญาณผิดปกติ
  const signals = r => Object.keys(r.f).filter(k => r.f[k] && !TRAITS.has(k)).sort();
  const pathKey = r => r.strat.join('+') + '>' + signals(r).join('+') + '>' + r.res;
  function paths(rounds, by, top, res = 'fraud_approved') {
    const m = new Map(), S = new Map(), tot = { n: 0, amt: 0 };
    for (const r of rounds) {
      if (!r.fraud) continue;
      const key = pathKey(r), w = r.w || 1;
      let p = m.get(key);
      if (!p) m.set(key, p = { key, res, strat: r.strat, sig: signals(r), n: 0, amt: 0, why: {} });
      // อัตราหลุดคิดต่อชุดวิธี ไม่แยกตามสัญญาณ เพราะเคสที่ไม่พบสัญญาณย่อมผ่านเกือบหมดอยู่แล้ว
      const g = r.strat.join('+'), q = S.get(g) || { tried: 0, slipped: 0, rows: 0 };
      S.set(g, p.all = q); q.tried += w; q.rows++; if (r.res === 'fraud_approved') q.slipped += w;
      if (r.res !== res) continue;
      const a = w * (r.amt || r.ask || 0);
      p.n += w; p.amt += a; tot.n += w; tot.amt += a;
      for (const c of new Set(r.codes)) p.why[c] = (p.why[c] || 0) + w;
    }
    const list = [...m.values()].filter(p => p.n > 0).sort((a, b) => b[by] - a[by] || b.n - a.n || (a.key < b.key ? -1 : 1));
    return { list: list.slice(0, top), distinct: list.length, tot };
  }
  /* เทียบอัตราผ่านช่วงแรกกับช่วงท้ายของแต่ละวิธี: table = { วิธี: [[ผ่าน, ทั้งหมด] x 3 ช่วง] }
     up = 1 หลุดมากขึ้น, -1 หลุดน้อยลง, 0 ยังแยกจากความบังเอิญไม่ได้ (Benjamini-Hochberg q < 0.05) */
  function progress(table, min) {
    const rows = Object.entries(table).filter(([, v]) => Math.min(v[0][1], v[2][1]) >= min).map(([key, v]) => {
      const [a, m, b] = v, p = x => x[1] ? x[0] / x[1] : null, e = pair(b[0], b[1] - b[0], a[0], a[1] - a[0]);
      return { key, v, a: p(a), m: p(m), b: p(b), d: p(b) - p(a), p: e && e.minExp >= 5 ? e.p : 1 };
    });
    bh(rows);
    for (const r of rows) r.up = r.q < .05 ? Math.sign(r.d) : 0;
    return { rows: rows.sort((x, y) => x.d - y.d), thin: Object.keys(table).length - rows.length };
  }
  return { progress, paths, pathKey, money, pair, bh, wilson, erfc, associations };
})();
if (typeof module !== 'undefined') module.exports = Stats;
