"use client";
import { useEffect } from "react";

// Lenis for smooth scrolling, skipped when the device asks for less motion (the layout's MOTION_FLAG script sets
// html.motion only when motion is allowed). The site's one motion moment is the crosswalk drawing itself.
export default function Motion() {
  useEffect(() => {
    if (!document.documentElement.classList.contains("motion")) return;
    let lenis: { destroy: () => void } | null = null;
    import("lenis").then(({ default: Lenis }) => { lenis = new Lenis({ autoRaf: true }); });
    return () => lenis?.destroy();
  }, []);
  return null;
}
