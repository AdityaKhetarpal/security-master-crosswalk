"use client";
import { useEffect, useRef } from "react";

type VantaEffect = {
  destroy: () => void;
  req?: number;
  renderer?: { render: (scene: unknown, camera: unknown) => void };
  scene?: unknown;
  camera?: unknown;
};

// How long the net moves before it settles into a still picture. Under five seconds, so it never needs a pause button
// (WCAG 2.2.2), and the graphics card goes quiet once the reader starts reading.
const SETTLE_MS = 4500;

// A faint Vanta.js "net" behind the opening screen: many sources, one record.
// three.js and Vanta are bundled with the site (no outside CDN) and load only on wide screens that allow motion.
export default function Vanta() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!document.documentElement.classList.contains("motion") || innerWidth < 700) return;
    let effect: VantaEffect | null = null;
    let cancelled = false;
    let timer = 0;
    const redraw = () => requestAnimationFrame(() => effect?.renderer?.render(effect.scene, effect.camera));
    const dark = matchMedia("(prefers-color-scheme: dark)").matches;
    Promise.all([import("three"), import("vanta/dist/vanta.net.min")])
      .then(([THREE, mod]) => {
        const NET = (mod as { default?: unknown }).default ?? mod;
        if (cancelled || !ref.current || typeof NET !== "function") return;
        effect = NET({
          el: ref.current, THREE, mouseControls: false, touchControls: false, gyroControls: false,
          color: dark ? 0x26303a : 0xd5dbe0, backgroundColor: dark ? 0x0d1014 : 0xffffff,
          points: 9, maxDistance: 22, spacing: 18, showDots: true, scale: 1, scaleMobile: 1,
        }) as VantaEffect;
        timer = window.setTimeout(() => {
          if (effect?.req) cancelAnimationFrame(effect.req);   // stop the loop; the last frame stays on the canvas
          addEventListener("resize", redraw);                  // a resize clears the canvas, so draw the still frame again
        }, SETTLE_MS);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      clearTimeout(timer);
      removeEventListener("resize", redraw);
      effect?.destroy();
    };
  }, []);
  return <div className="vanta" ref={ref} aria-hidden="true" />;
}
