/*
  The N-PORT step (crosswalk/nport.py), rewritten to run inside a web browser on www.sec.gov.

  Why it exists: the SEC refuses requests from shared cloud servers such as GitHub Actions, but a person's browser can
  download the quarterly ZIP normally. This script runs in that browser tab (paste it into the console on any sec.gov
  page), unpacks the ZIP in memory, applies exactly the rules of crosswalk/nport.py, and leaves a CSV of the universe
  in `window.SMC.universeCsv` plus a summary in `window.SMC.meta`. Nothing is sent anywhere.

  Differences from the Python version (recorded in knowledge/_meta/log.md):
  - The random 1,000 is drawn with mulberry32(42) and a Fisher-Yates shuffle over the remaining securities sorted by
    security id, instead of pandas' sample(random_state=42). Both are fixed-seed random draws; the ids differ.
  - Check-digit flags are added afterwards in Python (scripts/universe_from_csv.py), with crosswalk/checks.py.
*/
window.SMC = { log: [], done: false, error: null };
const log = (m) => { window.SMC.log.push(`${new Date().toISOString().slice(11, 19)} ${m}`); };

async function smcRun(zipBytes, quarter) {
  const CATS = new Set(["EC", "EP", "DBT"]);
  const TOP_N = 5000, TAIL_N = 1000, SEED = 42;
  const dv = new DataView(zipBytes.buffer, zipBytes.byteOffset, zipBytes.byteLength);

  // ---- 1. read the ZIP's central directory (with ZIP64 support: the holdings table is several GB unpacked)
  let eocd = -1;
  for (let i = zipBytes.length - 22; i >= Math.max(0, zipBytes.length - 70000); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("not a ZIP");
  let cdOffset = dv.getUint32(eocd + 16, true), cdCount = dv.getUint16(eocd + 10, true);
  if (cdOffset === 0xffffffff || cdCount === 0xffff) {                       // ZIP64 end record
    const loc = eocd - 20, z64 = Number(dv.getBigUint64(loc + 8, true));
    cdCount = Number(dv.getBigUint64(z64 + 32, true)); cdOffset = Number(dv.getBigUint64(z64 + 48, true));
  }
  const entries = {};
  for (let p = cdOffset, n = 0; n < cdCount; n++) {
    const method = dv.getUint16(p + 10, true);
    let comp = dv.getUint32(p + 20, true), size = dv.getUint32(p + 24, true), lho = dv.getUint32(p + 42, true);
    const nameLen = dv.getUint16(p + 28, true), extraLen = dv.getUint16(p + 30, true), commentLen = dv.getUint16(p + 32, true);
    const name = new TextDecoder().decode(zipBytes.subarray(p + 46, p + 46 + nameLen));
    for (let e = p + 46 + nameLen; e < p + 46 + nameLen + extraLen;) {     // ZIP64 extra field
      const id = dv.getUint16(e, true), len = dv.getUint16(e + 2, true);
      if (id === 1) {
        let q = e + 4;
        if (size === 0xffffffff) { size = Number(dv.getBigUint64(q, true)); q += 8; }
        if (comp === 0xffffffff) { comp = Number(dv.getBigUint64(q, true)); q += 8; }
        if (lho === 0xffffffff) { lho = Number(dv.getBigUint64(q, true)); }
      }
      e += 4 + len;
    }
    const stem = name.split("/").pop().replace(/\.[^.]+$/, "").toUpperCase();
    entries[stem] = { name, method, comp, size, lho };
    p += 46 + nameLen + extraLen + commentLen;
  }
  log(`zip entries: ${Object.keys(entries).join(", ")}`);

  // ---- 2. stream one table line by line
  async function eachRow(stem, onRow) {
    const e = entries[stem];
    if (!e) throw new Error(`missing table ${stem}`);
    const start = e.lho + 30 + dv.getUint16(e.lho + 26, true) + dv.getUint16(e.lho + 28, true);
    let stream = new Blob([zipBytes.subarray(start, start + e.comp)]).stream();
    if (e.method === 8) stream = stream.pipeThrough(new DecompressionStream("deflate-raw"));
    const reader = stream.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "", header = null, rows = 0;
    for (;;) {
      const { done, value } = await reader.read();
      const text = rest + (value ?? "");
      const lines = text.split("\n");
      rest = done ? "" : lines.pop();
      for (const raw of lines) {
        const line = raw.endsWith("\r") ? raw.slice(0, -1) : raw;
        if (!line) continue;
        const cells = line.split("\t");
        if (!header) { header = Object.fromEntries(cells.map((c, i) => [c.trim().toUpperCase(), i])); continue; }
        rows++;
        onRow(cells, header);
      }
      if (done) break;
    }
    log(`${stem}: ${rows.toLocaleString()} rows`);
    return header;
  }
  const col = (cells, h, k) => (h[k] === undefined ? "" : (cells[h[k]] ?? "").trim());

  // ---- 3. each fund's latest filing (an amendment replaces the filing it amends)
  const MON = { JAN: 1, FEB: 2, MAR: 3, APR: 4, MAY: 5, JUN: 6, JUL: 7, AUG: 8, SEP: 9, OCT: 10, NOV: 11, DEC: 12 };
  const dateNum = (s) => {
    let m = /^(\d{1,2})-([A-Za-z]{3})-(\d{4})/.exec(s); if (m) return +m[3] * 10000 + MON[m[2].toUpperCase()] * 100 + +m[1];
    m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s); if (m) return +m[1] * 10000 + +m[2] * 100 + +m[3];
    m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})/.exec(s); if (m) return +m[3] * 10000 + +m[1] * 100 + +m[2];
    return -1;
  };
  const sub = new Map();
  await eachRow("SUBMISSION", (c, h) => {
    const t = col(c, h, "SUB_TYPE");
    if (t === "NPORT-P" || t === "NPORT-P/A") sub.set(col(c, h, "ACCESSION_NUMBER"), { rep: dateNum(col(c, h, "REPORT_DATE")), fil: dateNum(col(c, h, "FILING_DATE")), repRaw: col(c, h, "REPORT_DATE") });
  });
  const best = new Map();   // series -> {acc, rep, fil}
  const netAssets = new Map();
  await eachRow("FUND_REPORTED_INFO", (c, h) => {
    const acc = col(c, h, "ACCESSION_NUMBER"), s = sub.get(acc);
    if (!s) return;
    const series = col(c, h, "SERIES_ID") || `acc:${acc}`;
    const b = best.get(series);
    if (!b || s.rep > b.rep || (s.rep === b.rep && (s.fil > b.fil || (s.fil === b.fil && acc > b.acc)))) best.set(series, { acc, rep: s.rep, fil: s.fil, repRaw: s.repRaw });
    netAssets.set(acc, parseFloat(col(c, h, "NET_ASSETS")));
  });
  const seriesOf = new Map([...best].map(([series, b]) => [b.acc, series]));
  const repDates = [...best.values()].map((b) => b.rep).filter((x) => x > 0).sort();
  log(`funds (series): ${best.size.toLocaleString()}`);

  // ---- 4. in-scope holdings from those filings
  const H = new Map();      // holding id -> holding
  let fixedValues = 0;
  await eachRow("FUND_REPORTED_HOLDING", (c, h) => {
    const series = seriesOf.get(col(c, h, "ACCESSION_NUMBER"));
    if (!series || !CATS.has(col(c, h, "ASSET_CAT"))) return;
    // CURRENCY_VALUE is the holding's value in US dollars (EXCHANGE_RATE is only the rate the fund used to convert it).
    // Some filers type the local-currency amount by mistake. Each holding also gives its share of the fund's net
    // assets, so when the dollar value contradicts that share by more than ten times, the value is rebuilt from it.
    const cur = col(c, h, "CURRENCY_CODE"), acc = col(c, h, "ACCESSION_NUMBER");
    let value = parseFloat(col(c, h, "CURRENCY_VALUE"));
    const pct = parseFloat(col(c, h, "PERCENTAGE")), na = netAssets.get(acc);
    if (pct > 0 && na > 0 && value > 0) {
      const implied = value / (pct / 100);
      if (implied > 10 * na || implied < na / 10) { value = (pct / 100) * na; fixedValues++; }
    }
    H.set(col(c, h, "HOLDING_ID"), {
      series, name: col(c, h, "ISSUER_NAME"), title: col(c, h, "ISSUER_TITLE"), lei: col(c, h, "ISSUER_LEI").toUpperCase(),
      cusipRaw: col(c, h, "ISSUER_CUSIP").toUpperCase(), cat: col(c, h, "ASSET_CAT"), itype: col(c, h, "ISSUER_TYPE"),
      country: col(c, h, "INVESTMENT_COUNTRY"), currency: cur, value, isin: "", ticker: "",
    });
  });
  await eachRow("IDENTIFIERS", (c, h) => {     // keep the largest ISIN and ticker per holding, as max() does in SQL
    const x = H.get(col(c, h, "HOLDING_ID"));
    if (!x) return;
    const isin = col(c, h, "IDENTIFIER_ISIN").toUpperCase(), tic = col(c, h, "IDENTIFIER_TICKER").toUpperCase();
    if (isin > x.isin) x.isin = isin;
    if (tic > x.ticker) x.ticker = tic;
  });
  log(`holdings in scope (equity and debt): ${H.size.toLocaleString()}; values rebuilt from % of net assets: ${fixedValues.toLocaleString()}`);

  // ---- 5. clean identifiers and give each holding one security id
  const cusipFromIsin = (i) => (i && (i.startsWith("US") || i.startsWith("CA")) && i.length === 12 ? i.slice(2, 11) : "");
  const placeholder = /^(0{9}|N\/A|NONE|9{9})$/;
  const kept = [];
  for (const x of H.values()) {
    x.isin = x.isin.length === 12 && /^[A-Z]{2}[A-Z0-9]{10}$/.test(x.isin) ? x.isin : "";
    x.cusip = x.cusipRaw.length === 9 && !placeholder.test(x.cusipRaw) ? x.cusipRaw : cusipFromIsin(x.isin);
    if ((x.isin || x.cusip) && x.value > 0 && Number.isFinite(x.value)) kept.push(x);
  }
  const counts = new Map();   // cusip -> isin -> count
  for (const x of kept) {
    const c = cusipFromIsin(x.isin);
    if (!c) continue;
    if (!counts.has(c)) counts.set(c, new Map());
    const m = counts.get(c); m.set(x.isin, (m.get(x.isin) ?? 0) + 1);
  }
  const mode = (arr) => {      // most frequent non-empty value; ties go to the smallest, like pandas' mode().iat[0]
    const m = new Map();
    for (const a of arr) if (a) m.set(a, (m.get(a) ?? 0) + 1);
    let bestV = "", bestN = 0;
    for (const [k, n] of m) if (n > bestN || (n === bestN && k < bestV)) { bestV = k; bestN = n; }
    return bestV;
  };
  const isinByCusip = new Map([...counts].map(([c, m]) => [c, mode([...m].flatMap(([i, n]) => Array(n).fill(i)))]));
  const groups = new Map();
  for (const x of kept) {
    const id = x.isin || isinByCusip.get(x.cusip) || x.cusip;
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(x);
  }

  // ---- 6. one row per security
  const secs = [];
  for (const [id, xs] of groups) {
    const leis = xs.map((x) => (/^[A-Z0-9]{20}$/.test(x.lei) ? x.lei : ""));
    secs.push({
      security_id: id, isin: mode(xs.map((x) => x.isin)), cusip: mode(xs.map((x) => x.cusip)), ticker: mode(xs.map((x) => x.ticker)),
      issuer_name: mode(xs.map((x) => x.name)), issuer_title: mode(xs.map((x) => x.title)), reported_lei: mode(leis),
      n_reported_leis: new Set(leis.filter(Boolean)).size, asset_cat: mode(xs.map((x) => x.cat)), issuer_type: mode(xs.map((x) => x.itype)),
      country: mode(xs.map((x) => x.country)), currency: mode(xs.map((x) => x.currency)), n_holdings: xs.length,
      n_funds: new Set(xs.map((x) => x.series)).size, value_usd: xs.reduce((s, x) => s + x.value, 0),
    });
  }
  secs.sort((a, b) => b.value_usd - a.value_usd || (a.security_id < b.security_id ? -1 : 1));
  secs.forEach((s, i) => { s.value_rank = i + 1; });
  const totalValue = secs.reduce((s, x) => s + x.value_usd, 0);

  // ---- 7. the locked universe: the 5,000 largest plus a fixed-seed random 1,000 of the rest
  const top = secs.slice(0, TOP_N).map((s) => ({ ...s, group: "top" }));
  const rest = secs.slice(TOP_N).sort((a, b) => (a.security_id < b.security_id ? -1 : 1));
  let t = SEED >>> 0;
  const rand = () => { t = (t + 0x6d2b79f5) >>> 0; let r = Math.imul(t ^ (t >>> 15), 1 | t); r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r; return ((r ^ (r >>> 14)) >>> 0) / 4294967296; };
  for (let i = 0; i < Math.min(TAIL_N, rest.length); i++) { const j = i + Math.floor(rand() * (rest.length - i)); [rest[i], rest[j]] = [rest[j], rest[i]]; }
  const tail = rest.slice(0, TAIL_N).map((s) => ({ ...s, group: "random" }));
  const uni = [...top, ...tail];

  const cols = ["security_id", "isin", "cusip", "ticker", "issuer_name", "issuer_title", "reported_lei", "n_reported_leis", "asset_cat",
    "issuer_type", "country", "currency", "n_holdings", "n_funds", "value_usd", "value_rank", "group"];
  const q = (v) => { const s = String(v ?? ""); return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  window.SMC.universeCsv = [cols.join(","), ...uni.map((r) => cols.map((c) => q(r[c])).join(","))].join("\n") + "\n";
  const fmt = (n) => `${String(n).slice(0, 4)}-${String(n).slice(4, 6)}-${String(n).slice(6, 8)}`;
  window.SMC.meta = {
    quarter, source: "browser", report_dates: repDates.length ? [fmt(repDates[0]), fmt(repDates.at(-1))] : [],
    funds: best.size, values_rebuilt: fixedValues, holdings_in_scope: kept.length, securities: secs.length, value_usd_in_scope: totalValue, universe: uni.length,
    top_value_share: top.reduce((s, x) => s + x.value_usd, 0) / totalValue,
  };
  log(`universe: ${uni.length} securities; csv ${(window.SMC.universeCsv.length / 1e6).toFixed(2)} MB`);
}
