"use client";
import { useEffect, useRef } from "react";

type Step = { rule: string; left: { label: string; value: string; code?: boolean }; right: { label: string; value: string; code?: boolean } };

// One real security walked across the five rules: what the funds reported on the left, what the crosswalk resolved on
// the right. The only animation on the site: each line draws across once, in rule order.
export default function Crosswalk({ title, steps, outcome }: { title: string; steps: Step[]; outcome: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let alive = true;
    import("gsap").then(({ gsap }) => {
      if (!alive) return;
      const lines = el.querySelectorAll(".cw-line i");
      const ticks = el.querySelectorAll(".cw-rule b");
      gsap.set(lines, { scaleX: 0 });
      gsap.set(ticks, { opacity: 0 });
      const tl = gsap.timeline({ delay: 0.25, defaults: { ease: "power2.inOut" } });
      lines.forEach((line, i) => {
        tl.to(line, { scaleX: 1, duration: 0.45 }, i * 0.32).to(ticks[i], { opacity: 1, duration: 0.2 }, i * 0.32 + 0.35);
      });
      tl.from(el.querySelector(".cw-outcome"), { opacity: 0, y: 6, duration: 0.35 });
    });
    return () => { alive = false; };
  }, []);
  return (
    <figure className="cw" ref={ref} aria-label={`How ${title} was matched, rule by rule`}>
      <div className="cw-head">
        <span>What the funds reported</span>
        <span className="cw-head-mid">Rule</span>
        <span>What the crosswalk resolved</span>
      </div>
      <ol className="cw-steps">
        {steps.map((s) => (
          <li key={s.rule} className="cw-step">
            <div className="cw-cell">
              <span className="cw-label">{s.left.label}</span>
              <span className={s.left.code ? "code" : "cw-text"}>{s.left.value}</span>
            </div>
            <div className="cw-line" aria-hidden="true"><i /></div>
            <div className="cw-rule"><b aria-hidden="true">✓</b> {s.rule}</div>
            <div className="cw-line" aria-hidden="true"><i /></div>
            <div className="cw-cell">
              <span className="cw-label">{s.right.label}</span>
              <span className={s.right.code ? "code" : "cw-text"}>{s.right.value}</span>
            </div>
          </li>
        ))}
      </ol>
      <figcaption className="cw-outcome">{outcome}</figcaption>
    </figure>
  );
}
