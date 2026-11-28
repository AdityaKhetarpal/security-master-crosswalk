import type { Metadata } from "next";
import fs from "node:fs";
import path from "node:path";
import { RULES, num, overview, quarterName } from "@/lib/data";

export const metadata: Metadata = {
  title: "How it runs",
  description: "The Airflow DAG, the dbt models and tests, the run history, the data sources and their terms, and the limits of the method.",
  alternates: { canonical: "/pipeline" },
};

type Run = { started: string; trigger: string; ok: boolean; steps: { step: string; seconds: number; ok: boolean }[] };

function runs(): Run[] {
  try {
    return JSON.parse(fs.readFileSync(path.join(process.cwd(), "public", "data", "runs.json"), "utf8")).slice(-8).reverse();
  } catch {
    return [];
  }
}

const REPO = "https://github.com/AdityaKhetarpal/security-master-crosswalk";
const TRIGGER: Record<string, string> = { schedule: "monthly schedule", push: "new data pushed", workflow_dispatch: "by hand", manual: "by hand" };

export default function Page() {
  const history = runs();
  return (
    <div className="wrap">
      <header className="head">
        <h1>How it runs</h1>
        <p>One Airflow DAG, six tasks, rerun every month. The same task code runs on a GitHub Actions schedule, so the run history below is public.</p>
      </header>

      <section className="section first">
        <h2>The DAG</h2>
        <p className="sub">The three enrichment tasks only need the universe, so they run side by side. A failed dbt test stops the run before anything is published.</p>
        <div className="dag" role="img" aria-label="Pipeline: extract, then OpenFIGI, GLEIF and EDGAR in parallel, then dbt build, then publish">
          <div className="dag-col"><div className="node">extract<small>N-PORT universe</small></div></div>
          <div className="dag-col fan">
            <div className="node">openfigi<small>FIGI per security</small></div>
            <div className="node">gleif<small>LEIs and ISIN-to-LEI file</small></div>
            <div className="node">edgar<small>ticker to CIK</small></div>
          </div>
          <div className="dag-col"><div className="node strong">dbt_build<small>14 models, 13 tests</small></div></div>
          <div className="dag-col"><div className="node">publish<small>CSV, Parquet, site data</small></div></div>
        </div>
        <p className="source">
          Code: <a href={`${REPO}/blob/main/dags/security_master_crosswalk.py`}>the DAG</a>, <a href={`${REPO}/tree/main/dbt/models`}>the dbt models</a>,{" "}
          <a href={`${REPO}/tree/main/crosswalk`}>the extract steps</a>. Every push runs the DAG once on Airflow 3.4 in CI.
        </p>
      </section>

      <section className="section">
        <h2>Recent runs</h2>
        {history.length === 0 ? (
          <p className="note">No run has been recorded yet. <a href={`${REPO}/actions/workflows/pipeline.yml`}>See the GitHub Actions history</a>.</p>
        ) : (
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Recent pipeline runs">
            <table>
              <thead><tr><th scope="col">Started (UTC)</th><th scope="col">Started by</th><th scope="col">Result</th><th scope="col" className="num">Minutes</th><th scope="col">Slowest step</th></tr></thead>
              <tbody>
                {history.map((r) => {
                  const slow = [...r.steps].sort((a, b) => b.seconds - a.seconds)[0];
                  const mins = r.steps.reduce((s, x) => s + x.seconds, 0) / 60;
                  return (
                    <tr key={r.started}>
                      <td>{r.started.replace("T", " ").slice(0, 16)}</td><td>{TRIGGER[r.trigger] ?? "by hand"}</td>
                      <td>{r.ok ? "succeeded" : `failed at ${r.steps.find((x) => !x.ok)?.step}`}</td>
                      <td className="num">{mins.toFixed(1)}</td><td>{slow ? `${slow.step} (${(slow.seconds / 60).toFixed(1)} min)` : "–"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="section prose">
        <h2>The five rules</h2>
        <p>They are checked in this order, and a security is sent to review at the first one it fails. They were written down before any data was downloaded.</p>
        <ol className="rules">{RULES.map((r) => <li key={r.n}><b>{r.name}.</b> {r.says}</li>)}</ol>

        <h2>The universe</h2>
        <p>
          {quarterName(overview.nport.quarter)}: each fund&apos;s latest N-PORT portfolio ({num(overview.nport.funds)} funds), equity and debt holdings
          with a CUSIP or ISIN, grouped into {num(overview.nport.securities)} unique securities. The universe is the 5,000 largest by total value plus a
          random 1,000 of the rest (seed 42), so the results don&apos;t only describe the best-known names.
        </p>

        <h2>Data and terms</h2>
        <ul>
          <li><b>SEC Form N-PORT data sets</b> and <b>SEC company tickers</b>: US government works, free to reuse. The SEC refuses requests from shared cloud servers, so these two files are downloaded by hand from sec.gov and attached to the repo&apos;s release.</li>
          <li><b>OpenFIGI API v3</b>: FIGI identifiers are dedicated to the public domain by Bloomberg. Keyless use allows 25 requests a minute; every answer is cached.</li>
          <li><b>GLEIF API and ISIN-to-LEI relationship file</b>: published by GLEIF as free, open data.</li>
        </ul>

        <h2>Limits</h2>
        <ul>
          <li>Rules, not a learned model. They are easy to audit, but they send some correct matches to review (for example when a fund writes a brand name instead of the legal name).</li>
          <li>The hand check is one reviewer reading 200 records. Every label is published in the repo so anyone can re-check it.</li>
          <li>One quarter only: identifier changes over time and corporate actions are not followed.</li>
          <li>Descriptive reference-data work on public data. Not investment advice, and not affiliated with the SEC, Bloomberg or GLEIF.</li>
        </ul>
      </section>
    </div>
  );
}
