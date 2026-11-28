import { RULES, num, pct } from "@/lib/data";

// The rules are checked in order, so this is a real sequence: how many securities are still in after each one.
// Blue is what is still matching; amber is what has been sent to review so far.
export default function RuleLadder({ total, failed }: { total: number; failed: Record<string, number> }) {
  // How many leave at each rule, and how many are still in afterwards (worked out before rendering).
  const steps = RULES.map((r) => ({ r, out: r.reasons.reduce((s, k) => s + (failed[k] ?? 0), 0) }));
  const lefts = steps.reduce<number[]>((acc, x) => [...acc, (acc.at(-1) ?? total) - x.out], []);
  return (
    <>
      <p className="ladder-key" aria-hidden="true">
        <span><i className="match" />still matching</span>
        <span><i className="hold" />sent to review so far</span>
      </p>
      <ol className="ladder">
        <li className="rung start">
          <span className="rung-name">Universe</span>
          <span className="rung-bar"><i style={{ width: "100%" }} /></span>
          <span className="rung-n">{num(total)}</span>
          <span className="rung-out" />
        </li>
        {steps.map(({ r, out }, i) => {
          const left = lefts[i];
          return (
            <li key={r.n} className="rung">
              <span className="rung-name"><span className="rung-no">{r.n}</span> {r.name}</span>
              <span className="rung-bar"><i style={{ width: `${(left / total) * 100}%` }} /></span>
              <span className="rung-n">{num(left)}</span>
              <span className="rung-out">{out ? `${num(out)} to review (${pct(out / total)})` : "none to review"}</span>
            </li>
          );
        })}
      </ol>
    </>
  );
}
