import { RULES, num, pct } from "@/lib/data";

// The rules are checked in order, so this is a real sequence: how many securities are still in after each one.
export default function RuleLadder({ total, failed }: { total: number; failed: Record<string, number> }) {
  let left = total;
  return (
    <ol className="ladder">
      <li className="rung start">
        <span className="rung-name">Universe</span>
        <span className="rung-bar"><i style={{ width: "100%" }} /></span>
        <span className="rung-n">{num(total)}</span>
        <span className="rung-out" />
      </li>
      {RULES.map((r) => {
        const out = r.reasons.reduce((s, k) => s + (failed[k] ?? 0), 0);
        left -= out;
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
  );
}
