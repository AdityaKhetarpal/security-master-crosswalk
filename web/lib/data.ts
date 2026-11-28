import overviewJson from "@/public/data/overview.json";
import resultsJson from "@/public/data/results.json";
import lookupJson from "@/public/data/lookup.json";

export type Row = Record<string, string | number | null>;
type Metric = { universe_group: string; securities: number; resolved: number; review: number; review_per_1000: number; value_usd: number; value_usd_resolved: number };
type Reason = { review_reason: string; universe_group: string; n: number; value_usd: number };
type Conflict = { conflict: string; n: number; value_usd: number };
type Q = { share: number | null; low: number; high: number; target: number; verdict: string } & Record<string, number | string | null>;

export const overview = overviewJson as unknown as {
  nport: { quarter: string; funds: number; holdings_in_scope: number; securities: number; value_usd_in_scope: number; top_value_share: number; report_dates: string[] };
  metrics: Metric[]; reasons: Reason[]; conflicts: Conflict[];
};
export const results = resultsJson as unknown as {
  quarter: string; q1: Q; q2: Q; q3: Q;
  business: { review_per_1000: number; value_share_resolved: number; conflicts: Record<string, number>; resolved_by_group: Record<string, number> };
  reasons: Record<string, number>;
  exploratory: { name_mismatch_check: { checked: number; yes: number; no: number; unclear: number }; resolved_if_lei_confirms_issuer: number };
};

const lk = lookupJson as unknown as { columns: string[]; rows: (string | number | null)[][] };
export const rows: Row[] = lk.rows.map((r) => Object.fromEntries(lk.columns.map((c, i) => [c, r[i]])));
export const metric = (g: string) => overview.metrics.find((m) => m.universe_group === g)!;

// The five locked rules, in the order they are checked. Each review reason belongs to one rule.
export const RULES = [
  { n: 1, name: "One FIGI", says: "OpenFIGI returns exactly one share-class FIGI (or, for a bond, one FIGI).", reasons: ["no_figi", "ambiguous_figi"] },
  { n: 2, name: "Check digits", says: "The ISIN and CUSIP check digits are valid, so the code wasn't mistyped.", reasons: ["invalid_check_digit"] },
  { n: 3, name: "Live issuer LEI", says: "The LEI the funds reported exists in GLEIF and is ISSUED or LAPSED.", reasons: ["reported_lei_bad_checksum", "reported_lei_not_in_gleif", "reported_lei_inactive"] },
  { n: 4, name: "LEI sources agree", says: "N-PORT and GLEIF's ISIN-to-LEI file name the same issuer.", reasons: ["lei_disagreement"] },
  { n: 5, name: "Names agree", says: "The fund's issuer name and OpenFIGI's name match after cleaning.", reasons: ["name_mismatch"] },
] as const;

export const REASON_TEXT: Record<string, string> = {
  no_figi: "OpenFIGI doesn't know the identifier",
  ambiguous_figi: "the identifier points to more than one security",
  invalid_check_digit: "an identifier fails its check digit",
  reported_lei_bad_checksum: "the reported LEI fails its check digits",
  reported_lei_not_in_gleif: "the reported LEI isn't in GLEIF",
  reported_lei_inactive: "the reported LEI is retired, merged or annulled",
  lei_disagreement: "N-PORT and GLEIF name different issuers",
  name_mismatch: "the issuer names don't match",
};

export const pct = (x: number | null | undefined, d = 1) => {
  if (x == null || Number.isNaN(x)) return "–";
  const f = 10 ** d;
  return `${(Math.round(x * 100 * f + 1e-9) / f).toFixed(d)}%`;   // round half up, so 78.15% shows as 78.2%
};
export const num = (x: number) => x.toLocaleString("en-US");
export const usd = (x: number) =>
  x >= 1e12 ? `$${(x / 1e12).toFixed(2)} trillion` : x >= 1e9 ? `$${(x / 1e9).toFixed(1)} billion` : `$${(x / 1e6).toFixed(0)} million`;
export const quarterName = (q: string) => {
  const m = /^(\d{4})q([1-4])$/.exec(q);
  return m ? `${["January–March", "April–June", "July–September", "October–December"][+m[2] - 1]} ${m[1]}` : q;
};
