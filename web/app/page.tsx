import Link from "next/link";
import Vanta from "@/components/Vanta";
import Crosswalk, { type Case, type Step } from "@/components/Crosswalk";
import RuleLadder from "@/components/RuleLadder";
import Dots from "@/components/Dots";
import { metric, num, overview, pct, quarterName, results, rows, usd, type Row } from "@/lib/data";

const LD = {
  "@context": "https://schema.org", "@type": "Dataset",
  name: "Security Master Crosswalk: US fund holdings matched to FIGI and LEI",
  description: "The securities US mutual funds and ETFs report in SEC Form N-PORT, matched to OpenFIGI identifiers and GLEIF legal entities by five rules fixed in advance, with a review queue for everything that fails a rule.",
  url: "https://security-master-crosswalk.vercel.app",
  isBasedOn: ["https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets", "https://www.openfigi.com", "https://www.gleif.org"],
  sameAs: "https://github.com/AdityaKhetarpal/security-master-crosswalk",
  keywords: ["security master", "reference data", "FIGI", "LEI", "N-PORT", "dbt", "Airflow"],
  creator: { "@type": "Person", name: "Aditya Khetarpal", url: "https://www.linkedin.com/in/adityakhetarpal" },
};

const s = (v: unknown) => (v == null ? "–" : String(v));

export default function Home() {
  const all = metric("all");
  const ex = results.exploratory.name_mismatch_check;
  const q1 = results.q1, q2 = results.q2, q3 = results.q3;
  const featured =
    rows.find((r) => r.status === "resolved" && r.reported_lei && r.mapped_lei && r.cik) ??
    rows.find((r) => r.status === "resolved")!;
  // The largest security that passed rules 1 to 4 and failed only on the names: the most common way into the queue.
  const held =
    rows.find((r) => r.review_reason === "name_mismatch" && r.reported_lei && r.reported_lei === r.mapped_lei && r.cik) ??
    rows.find((r) => r.review_reason === "name_mismatch");
  const failed = results.reasons;
  const stepsFor = (r: Row, namesOk: boolean): Step[] => [
    { rule: "One FIGI", ok: true, left: { label: "ISIN", value: s(r.isin), code: true }, right: { label: "Share-class FIGI", value: s(r.figi), code: true } },
    { rule: "Check digits", ok: true, left: { label: "CUSIP", value: s(r.cusip), code: true }, right: { label: "Both codes", value: "valid" } },
    { rule: "Live issuer LEI", ok: true, left: { label: "Issuer LEI", value: s(r.reported_lei), code: true }, right: { label: "GLEIF legal name", value: s(r.issuer_legal_name) } },
    { rule: "LEI sources agree", ok: true, left: { label: "Reported by the funds", value: s(r.reported_lei), code: true }, right: { label: "GLEIF ISIN-to-LEI file", value: s(r.mapped_lei), code: true } },
    { rule: "Names agree", ok: namesOk, left: { label: "Issuer name", value: s(r.nport_issuer_name) }, right: { label: "OpenFIGI name", value: s(r.figi_name) } },
  ];
  const cases: Case[] = [
    {
      key: "matched", tab: "Matched", tone: "match", title: s(featured.figi_name), steps: stepsFor(featured, true),
      outcome: `${s(featured.nport_issuer_name)} passed all five rules and became one row in the security master${featured.cik ? `, joined to SEC CIK ${featured.cik}` : ""}.`,
    },
  ];
  if (held) {
    cases.push({
      key: "review", tab: "Needs a person", tone: "hold", title: s(held.figi_name), steps: stepsFor(held, false),
      outcome: `The funds call it “${s(held.nport_issuer_name)}” and OpenFIGI calls it “${s(held.figi_name)}”: the same company, but the names don’t match, so after passing four rules it waits for a person. Most of the queue looks like this: of ${ex.checked} checked by hand, ${ex.yes} were the right security anyway.`,
    });
  }

  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(LD) }} />
      <section className="hero">
        <Vanta />
        <div className="wrap hero-in">
          <h1 className="display">
            <span className="t-match">{pct(q1.share, 0)}</span> of the securities US funds hold match one FIGI and one issuer on their own. The
            other <span className="t-hold">{pct(1 - (q1.share ?? 0), 0)}</span> need a person.
          </h1>
          <p className="lead">
            We took {num(all.securities)} securities from the portfolios US mutual funds and ETFs filed with the SEC in {quarterName(overview.nport.quarter)},
            and matched each one to a global identifier (FIGI) and a legal entity (LEI) using five rules fixed before any data was
            downloaded. A security that breaks any rule goes to a review queue with the reason.
          </p>
          <p className="hero-links">
            <Link href="/lookup">Look up any of the {num(all.securities)} securities</Link>, or open <Link href="/review">the review queue</Link>.
          </p>
        </div>
        <div className="wrap">
          <Crosswalk cases={cases} />
        </div>
      </section>

      <div className="wrap">
        <section className="section">
          <h2>Where securities drop out</h2>
          <p className="sub">
            The rules run in order, and a security leaves at the first one it fails. Counts are for all {num(all.securities)} securities:
            the {num(metric("top")?.securities ?? 0)} largest by value plus a random {num(metric("random")?.securities ?? 0)} of the rest.
          </p>
          <RuleLadder total={all.securities} failed={failed} />
          <p className="source">Source: SEC Form N-PORT data set {overview.nport.quarter}; OpenFIGI API v3; GLEIF API and ISIN-to-LEI file. Built by the dbt models in the repo.</p>
        </section>

        <section className="section">
          <h2>Three questions, decided in advance</h2>
          <p className="sub">Each target and its pass rule were locked on 27 November 2026. Ranges are 90% Wilson intervals.</p>
          <table className="verdicts">
            <thead><tr><th scope="col">Question</th><th scope="col">Target</th><th scope="col">Result</th><th scope="col">Verdict</th></tr></thead>
            <tbody>
              <tr>
                <th scope="row">How many resolve with no person involved?</th>
                <td>85% or more</td>
                <td>{pct(q1.share)} <span className="range">({pct(q1.low)} to {pct(q1.high)})</span></td>
                <td><span className={`v v-${q1.verdict.replace(" ", "-")}`}>{q1.verdict}</span></td>
              </tr>
              <tr>
                <th scope="row">Are the automatic matches right? (200 checked by hand)</th>
                <td>98% or more</td>
                <td>{q2.verdict === "pending" ? "being checked" : <>{pct(q2.share)} <span className="range">({pct(q2.low)} to {pct(q2.high)})</span></>}</td>
                <td><span className={`v v-${q2.verdict.replace(" ", "-")}`}>{q2.verdict}</span></td>
              </tr>
              <tr>
                <th scope="row">When N-PORT and GLEIF both name the issuer, do they agree?</th>
                <td>95% or more</td>
                <td>{pct(q3.share)} <span className="range">({pct(q3.low)} to {pct(q3.high)})</span></td>
                <td><span className={`v v-${q3.verdict.replace(" ", "-")}`}>{q3.verdict}</span></td>
              </tr>
            </tbody>
          </table>
        </section>

        <section className="section">
          <h2>Found after the test: the name rule is the strict one</h2>
          <p className="body-copy">
            Not part of the locked test. Most of the review queue ({num(results.reasons.name_mismatch ?? 0)} securities) failed only because the fund&apos;s
            issuer name and OpenFIGI&apos;s name didn&apos;t match. OpenFIGI abbreviates: &ldquo;US TREASURY N/B&rdquo;, &ldquo;CA HSG FIN AGY-T&rdquo;.
            A person checked {ex.checked} of them by hand:
          </p>
          <Dots yes={ex.yes} no={ex.no} unclear={ex.unclear} />
          <p className="sub">
            If a confirmed issuer LEI could stand in for the name, {pct(results.exploratory.resolved_if_lei_confirms_issuer, 0)} of these would resolve on
            their own. The rule stays as locked; this is the change to test next quarter.
          </p>
        </section>

        <section className="section split">
          <div>
            <h2>What it means for data operations</h2>
            <p className="sub">The numbers a team running this job would track each month.</p>
          </div>
          <dl className="facts">
            <div><dt>Securities a person has to look at, per 1,000</dt><dd>{num(Math.round(results.business.review_per_1000))}</dd></div>
            <div><dt>Share of the universe&apos;s value resolved automatically</dt><dd>{pct(results.business.value_share_resolved)}</dd></div>
            <div><dt>Equity and debt holdings the funds reported (funds that hold other funds count twice)</dt><dd>{usd(overview.nport.value_usd_in_scope)}</dd></div>
            <div><dt>Funds whose latest portfolio was read</dt><dd>{num(overview.nport.funds)}</dd></div>
          </dl>
        </section>

        <section className="section">
          <div className="callout">
            <p>
              Every rule is plain SQL in dbt, every step is a task in one Airflow DAG, and the pipeline reruns every month. Look up any of
              the {num(all.securities)} securities, or see what landed in the review queue and why.
            </p>
            <p className="actions">
              <Link className="btn" href="/lookup">Look up a security</Link>
              <Link className="btn ghost" href="/review">See the review queue</Link>
            </p>
          </div>
        </section>
      </div>
    </>
  );
}
