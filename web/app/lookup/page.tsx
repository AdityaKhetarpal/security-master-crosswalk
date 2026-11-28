import type { Metadata } from "next";
import Lookup from "@/components/Lookup";
import { num, rows } from "@/lib/data";

export const metadata: Metadata = {
  title: "Look up a security",
  description: "Search the crosswalk by name, ticker, ISIN, CUSIP, FIGI, LEI or SEC CIK and see every identifier and whether it resolved.",
  alternates: { canonical: "/lookup" },
};

export default function Page() {
  return (
    <div className="wrap">
      <header className="head">
        <h1>Look up a security</h1>
        <p>All {num(rows.length)} securities in the universe, with every identifier the crosswalk found and, if a person needs to look, why.</p>
      </header>
      <Lookup initial={rows.slice(0, 12)} />
    </div>
  );
}
