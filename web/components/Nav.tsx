"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import Mark from "./Mark";

// Short labels so all four fit on a 390px phone. If they still don't fit (narrower phones, larger text), the row
// scrolls sideways and its right edge fades, so the hidden link is signposted.
const LINKS = [
  ["/", "Results"],
  ["/lookup", "Lookup"],
  ["/review", "Review queue"],
  ["/pipeline", "Pipeline"],
] as const;

export default function Nav() {
  const path = usePathname();
  const nav = useRef<HTMLElement>(null);
  const [more, setMore] = useState(false);
  useEffect(() => {
    const el = nav.current;
    if (!el) return;
    const check = () => setMore(el.scrollWidth - el.clientWidth - el.scrollLeft > 2);
    check();
    el.addEventListener("scroll", check, { passive: true });
    const ro = new ResizeObserver(check);
    ro.observe(el);
    return () => { el.removeEventListener("scroll", check); ro.disconnect(); };
  }, []);
  return (
    <header className="top">
      <div className="wrap">
        <Link href="/" className="brand" aria-label="Security Master Crosswalk home"><Mark />Security Master Crosswalk</Link>
        <nav className={`nav${more ? " more" : ""}`} aria-label="Pages" ref={nav}>
          {LINKS.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
