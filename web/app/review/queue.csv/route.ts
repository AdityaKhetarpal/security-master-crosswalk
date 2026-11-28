import { REASON_TEXT, results, rows } from "@/lib/data";

// The whole review queue as a CSV, built once at deploy time from the same data as the page.
export const dynamic = "force-static";

const COLS = ["security_id", "isin", "cusip", "figi", "figi_name", "nport_issuer_name", "issuer_lei", "reported_lei", "mapped_lei",
  "cik", "review_reason", "value_usd", "n_funds", "value_rank"] as const;

const cell = (v: unknown) => {
  const t = v == null ? "" : String(v);
  return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};

export function GET() {
  const queue = rows.filter((r) => r.status === "review");
  const lines = [
    [...COLS, "reason_in_words"].join(","),
    ...queue.map((r) => [...COLS.map((c) => cell(r[c])), cell(REASON_TEXT[String(r.review_reason)])].join(",")),
  ];
  return new Response(lines.join("\n") + "\n", {
    headers: {
      "content-type": "text/csv; charset=utf-8",
      "content-disposition": `attachment; filename="review_queue_${results.quarter}.csv"`,
    },
  });
}
