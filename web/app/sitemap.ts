import type { MetadataRoute } from "next";

const SITE = "https://security-master-crosswalk.vercel.app";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", "/lookup", "/review", "/pipeline"].map((path) => ({ url: `${SITE}${path}`, lastModified: "2026-11-27", changeFrequency: "monthly", priority: path ? 0.7 : 1 }));
}
