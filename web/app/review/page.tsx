import type { Metadata } from "next";
import { REASON_TEXT, RULES, num, overview, pct, rows, usd } from "@/lib/data";

export const metadata: Metadata = {
  title: "Review queue",
  description: "The securities that failed a matching rule, why they failed, and where the public sources disagree with each other.",
  alternates: { canonical: "/review" },
};

export default function Page() {
  const queue = rows.filter((r) => r.status === "review");
  const total = rows.length;
  const byReason = new Map<string, { n: number; value: number }>();
  for (const r of queue) {
    const k = String(r.review_reason);
    const cur = byReason.get(k) ?? { n: 0, value: 0 };
    byReason.set(k, { n: cur.n + 1, value: cur.value + Number(r.value_usd ?? 0) });
  }
  const top = queue.slice(0, 40);
  return (
    <div className="wrap">
      <header className="head">
        <h1>The review queue</h1>
        <p>
          {num(queue.length)} of {num(total)} securities ({pct(queue.length / total)}) failed at least one rule. Each is listed under the first
          rule it failed, the way a data-operations analyst would work through them.{" "}
          <a href="/review/queue.csv" download>Download all {num(queue.length)} as a CSV</a>.
        </p>
      </header>

      <section className="section first">
        <h2>Why they need a person</h2>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Review reasons">
          <table>
            <thead><tr><th scope="col">Rule</th><th scope="col">Reason</th><th scope="col" className="num">Securities</th><th scope="col" className="num">Value held</th></tr></thead>
            <tbody>
              {RULES.flatMap((rule) => rule.reasons.map((k) => {
                const v = byReason.get(k);
                return (
                  <tr key={k}>
                    <td>{rule.n}. {rule.name}</td><td>{REASON_TEXT[k]}</td>
                    <td className="num">{num(v?.n ?? 0)}</td><td className="num">{v ? usd(v.value) : "–"}</td>
                  </tr>
                );
              }))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <h2>Where the sources disagree</h2>
        <p className="sub">
          One security can show more than one conflict, and these counts include every security, not only the first rule each one failed. That is
          why a conflict can appear here when its rule shows no securities above: those securities had already failed an earlier rule.
        </p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Conflicts between sources">
          <table>
            <thead><tr><th scope="col">Conflict</th><th scope="col" className="num">Securities</th><th scope="col" className="num">Value held</th></tr></thead>
            <tbody>
              {overview.conflicts.map((c) => (
                <tr key={c.conflict}><td>{c.conflict}</td><td className="num">{num(c.n)}</td><td className="num">{usd(c.value_usd)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section">
        <h2>The 40 largest in the queue</h2>
        <p className="sub">
          By value held. The other {num(queue.length - top.length)} are in the CSV and in the <a href="/lookup">lookup</a>. A dash means the source had no
          value for that field.
        </p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Largest securities in the review queue">
          <table>
            <thead><tr><th scope="col">Security</th><th scope="col">Funds called it</th><th scope="col">OpenFIGI calls it</th><th scope="col">Reason</th><th scope="col" className="num">Value held</th></tr></thead>
            <tbody>
              {top.map((r) => (
                <tr key={String(r.security_id)}>
                  <td className="code">{String(r.security_id)}</td>
                  <td>{String(r.nport_issuer_name ?? "–")}</td>
                  <td>{String(r.figi_name ?? "–")}</td>
                  <td>{REASON_TEXT[String(r.review_reason)]}</td>
                  <td className="num">{usd(Number(r.value_usd ?? 0))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
