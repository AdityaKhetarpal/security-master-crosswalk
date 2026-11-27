import type { Metadata, Viewport } from "next";
import "@fontsource-variable/public-sans";
import "@fontsource-variable/red-hat-mono";
import "./globals.css";
import Nav from "@/components/Nav";
import Motion from "@/components/Motion";
import { SpeedInsights } from "@vercel/speed-insights/next";

const SITE = "https://security-master-crosswalk.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  alternates: { canonical: "/" },
  twitter: { card: "summary_large_image" },
  authors: [{ name: "Aditya Khetarpal", url: "https://www.linkedin.com/in/adityakhetarpal" }],
  title: { default: "Security Master Crosswalk: US fund holdings matched to FIGI and LEI", template: "%s · Security Master Crosswalk" },
  description:
    "The securities US mutual funds and ETFs hold, from SEC Form N-PORT, matched to OpenFIGI identifiers and GLEIF legal entities by five rules fixed in advance. Airflow DAG, dbt models and tests, and a public review queue.",
  openGraph: { title: "Security Master Crosswalk", description: "US fund holdings matched to one FIGI and one legal entity, with a review queue for the rest.", url: SITE, siteName: "Security Master Crosswalk", type: "website" },
};

export const viewport: Viewport = {
  themeColor: [{ media: "(prefers-color-scheme: light)", color: "#ffffff" }, { media: "(prefers-color-scheme: dark)", color: "#0d1014" }],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip" href="#main">Skip to content</a>
        <Nav />
        <main id="main">{children}</main>
        <footer>
          <div className="wrap">
            <span>Data: SEC Form N-PORT data sets and company tickers (US government works), OpenFIGI API (FIGIs are public domain), GLEIF API and ISIN-to-LEI file.</span>
            <span>Reference-data research on public data. Not investment advice. Not affiliated with the SEC, Bloomberg or GLEIF.</span>
            <span>
              <a href="https://github.com/AdityaKhetarpal/security-master-crosswalk">Code, notebooks and data on GitHub</a>. Built by{" "}
              <a href="https://www.linkedin.com/in/adityakhetarpal">Aditya Khetarpal</a>
            </span>
          </div>
        </footer>
        <Motion />
        <SpeedInsights />
      </body>
    </html>
  );
}
