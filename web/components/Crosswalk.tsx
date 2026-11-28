"use client";
import { useEffect, useRef, useState } from "react";

type Side = { label: string; value: string; code?: boolean };
export type Step = { rule: string; ok: boolean; left: Side; right: Side };
export type Case = { key: string; tab: string; tone: "match" | "hold"; title: string; steps: Step[]; outcome: string };

// One real security walked across the five rules: what the funds reported on the left, what the crosswalk resolved on
// the right. Two cases: one that matched on its own and one that a person has to look at. The only animation on the
// site: the lines draw across once, in rule order, when the figure comes into view and again when the case changes.
export default function Crosswalk({ cases }: { cases: Case[] }) {
  const ref = useRef<HTMLElement>(null);
  const [active, setActive] = useState(0);
  const seen = useRef(false);
  const c = cases[active];

  useEffect(() => {
    const el = ref.current;
    const root = document.documentElement;
    if (!el || !root.classList.contains("motion")) return;
    let alive = true;
    let tl: { kill: () => void } | null = null;
    const play = () =>
      import("gsap")
        .then(({ gsap }) => {
          if (!alive) return;
          const lines = el.querySelectorAll(".cw-line i");
          const ticks = el.querySelectorAll(".cw-rule b");
          const t = gsap.timeline({ defaults: { ease: "power2.out" } });
          t.fromTo(lines, { scaleX: 0 }, { scaleX: 1, duration: 0.4, stagger: 0.14 }, 0);
          t.fromTo(ticks, { opacity: 0 }, { opacity: 1, duration: 0.18, stagger: 0.28 }, 0.3);
          t.fromTo(el.querySelector(".cw-outcome"), { opacity: 0, y: 6 }, { opacity: 1, y: 0, duration: 0.3 }, ">-0.1");
          tl = t;
        })
        .catch(() => root.classList.remove("motion"));   // if GSAP fails to load, show the finished figure
    if (seen.current) {
      play();
    } else {
      const io = new IntersectionObserver(([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        seen.current = true;
        play();
      }, { threshold: 0.35 });
      io.observe(el);
      return () => { alive = false; io.disconnect(); tl?.kill(); };
    }
    return () => { alive = false; tl?.kill(); };
  }, [active]);

  return (
    <figure className={`cw cw-${c.tone}`} ref={ref} aria-labelledby="cw-caption">
      <div className="cw-switch" role="group" aria-label="Example security">
        {cases.map((x, i) => (
          <button key={x.key} type="button" className={`cw-tab ${x.tone}`} aria-pressed={i === active} onClick={() => setActive(i)}>
            {x.tab}
          </button>
        ))}
      </div>
      <div className="cw-head" aria-hidden="true">
        <span>What the funds reported</span>
        <span className="cw-head-mid">Rule</span>
        <span>What the crosswalk resolved</span>
      </div>
      <ol className="cw-steps" key={c.key}>
        {c.steps.map((s) => (
          <li key={s.rule} className={`cw-step${s.ok ? "" : " fail"}`}>
            <div className="cw-cell">
              <span className="cw-label">{s.left.label}</span>
              <span className={s.left.code ? "code" : "cw-text"}>{s.left.value}</span>
            </div>
            <div className="cw-line" aria-hidden="true"><i /></div>
            <div className="cw-rule">
              <b aria-hidden="true">{s.ok ? "✓" : "✕"}</b> {s.rule}
              <span className="visually-hidden">{s.ok ? ": passed" : ": failed"}</span>
            </div>
            <div className="cw-line" aria-hidden="true"><i /></div>
            <div className="cw-cell">
              <span className="cw-label">{s.right.label}</span>
              <span className={s.right.code ? "code" : "cw-text"}>{s.right.value}</span>
            </div>
          </li>
        ))}
      </ol>
      <figcaption id="cw-caption" className="cw-outcome" aria-live="polite">{c.outcome}</figcaption>
    </figure>
  );
}
