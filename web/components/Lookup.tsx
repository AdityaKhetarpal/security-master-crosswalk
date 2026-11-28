"use client";
import { useEffect, useMemo, useState } from "react";

type Row = Record<string, string | number | null>;
const REASON: Record<string, string> = {
  no_figi: "OpenFIGI doesn't know the identifier", ambiguous_figi: "the identifier points to more than one security",
  invalid_check_digit: "an identifier fails its check digit", reported_lei_bad_checksum: "the reported LEI fails its check digits",
  reported_lei_not_in_gleif: "the reported LEI isn't in GLEIF", reported_lei_inactive: "the reported LEI is retired, merged or annulled",
  lei_disagreement: "N-PORT and GLEIF name different issuers", name_mismatch: "the issuer names don't match",
};
const FIELDS: [string, string, boolean][] = [
  ["isin", "ISIN", true], ["cusip", "CUSIP", true], ["figi", "Share-class FIGI", true], ["composite_figi", "Composite FIGI", true],
  ["figi_ticker", "Ticker (OpenFIGI)", true], ["figi_name", "Name (OpenFIGI)", false], ["security_type2", "Security type", false],
  ["nport_issuer_name", "Issuer name (N-PORT)", false], ["nport_title", "Title (N-PORT)", false], ["issuer_lei", "Issuer LEI", true],
  ["issuer_legal_name", "Legal name (GLEIF)", false], ["reported_lei", "LEI the funds reported", true], ["mapped_lei", "LEI in GLEIF's ISIN file", true],
  ["cik", "SEC CIK", true], ["country", "Country", false], ["n_funds", "Funds holding it", false], ["value_rank", "Rank by value", false],
];

// `initial` is the 12 largest securities, rendered on the server so the page has content before (and without) JavaScript.
export default function Lookup({ initial }: { initial: Row[] }) {
  const [data, setData] = useState<Row[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [q, setQ] = useState("");
  const [pick, setPick] = useState<Row | null>(initial[0] ?? null);

  useEffect(() => {
    fetch("/data/lookup.json")
      .then((r) => r.json())
      .then((j: { columns: string[]; rows: (string | number | null)[][] }) => {
        const rows = j.rows.map((r) => Object.fromEntries(j.columns.map((c, i) => [c, r[i]])));
        setData(rows);
      })
      .catch(() => setFailed(true));
  }, []);

  const hits = useMemo(() => {
    const all = data ?? initial;
    const t = q.trim().toUpperCase();
    if (!t) return all.slice(0, 12);
    return all.filter((r) =>
      ["isin", "cusip", "figi", "figi_ticker", "issuer_lei", "cik"].some((k) => String(r[k] ?? "").toUpperCase() === t) ||
      String(r.nport_issuer_name ?? "").toUpperCase().includes(t) || String(r.figi_name ?? "").toUpperCase().includes(t),
    ).slice(0, 12);
  }, [data, initial, q]);

  if (failed) return <p className="note">The lookup file didn&apos;t load. Reload the page to try again.</p>;
  return (
    <div className="lookup">
      <div>
        <label htmlFor="q" className="field-label">Search by name, ticker, ISIN, CUSIP, FIGI, LEI or CIK</label>
        <input id="q" className="field" value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. Apple, NVDA, US0378331005"
          autoComplete="off" spellCheck={false} />
        <p className="hint" aria-live="polite">{q ? (data ? `${hits.length === 12 ? "First 12" : hits.length} matches` : "Loading all securities…") : "The 12 largest by value"}</p>
        <ul className="hits">
          {hits.map((r) => (
            <li key={String(r.security_id)}>
              <button type="button" aria-pressed={pick?.security_id === r.security_id} onClick={() => setPick(r)}>
                <span className="hit-name">{String(r.figi_name ?? r.nport_issuer_name ?? r.security_id)}</span>
                <span className="code">{String(r.security_id)}</span>
                <span className={`badge ${r.status}`}>{r.status === "resolved" ? "resolved" : "review"}</span>
              </button>
            </li>
          ))}
          {data && q && hits.length === 0 && <li className="note">Nothing in the {data.length.toLocaleString("en-US")} securities matches that. Try a ticker or an ISIN.</li>}
        </ul>
      </div>
      {pick && (
        <article className="record" aria-live="polite">
          <h2>{String(pick.figi_name ?? pick.nport_issuer_name)}</h2>
          <p className={`status-line ${pick.status}`}>
            {pick.status === "resolved" ? "Resolved: passed all five rules." : `Needs review: ${REASON[String(pick.review_reason)] ?? pick.review_reason}.`}
          </p>
          <dl className="record-fields">
            {FIELDS.map(([k, label, code]) => (
              <div key={k}><dt>{label}</dt><dd className={code ? "code" : undefined}>{pick[k] == null || pick[k] === "" ? "–" : String(pick[k])}</dd></div>
            ))}
          </dl>
        </article>
      )}
    </div>
  );
}
