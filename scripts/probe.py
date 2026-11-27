"""Probe every source once and save small samples, so field names are confirmed before any code depends on them.

Runs in GitHub Actions (the SEC, OpenFIGI and GLEIF are not reachable from the build sandbox).
Writes data/raw/samples/*.json and a human-readable data/raw/samples/README.md. Reads only headers and a few rows.
"""
import csv
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "samples"
OUT.mkdir(parents=True, exist_ok=True)
SEC_UA = {"User-Agent": "Aditya Khetarpal 80028073+AdityaKhetarpal@users.noreply.github.com"}
notes: list[str] = []


def save(name: str, obj) -> None:
    (OUT / name).write_text(json.dumps(obj, indent=2, default=str)[:200_000])


def step(title: str):
    print(f"\n== {title}", flush=True)
    notes.append(f"\n## {title}\n")


def note(line: str) -> None:
    print(line, flush=True)
    notes.append(line + "\n")


# 1. N-PORT: list the quarterly ZIPs, open the newest, print every file's header and three rows
step("SEC N-PORT data sets")
page_url = "https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets"
page = requests.get(page_url, headers=SEC_UA, timeout=60)
note(f"- page status {page.status_code}")
links = sorted(set(re.findall(r'href="([^"]+?\.zip)"', page.text)))
links = [l if l.startswith("http") else "https://www.sec.gov" + l for l in links]
note(f"- {len(links)} zip links; last five: {links[-5:]}")
pdfs = sorted(set(re.findall(r'href="([^"]+?\.pdf)"', page.text)))
note(f"- pdf links: {pdfs[:6]}")
save("nport_links.json", {"zips": links, "pdfs": pdfs})
nport_schema = {}
if links:
    newest = sorted(links, key=lambda u: re.findall(r"(\d{4}q\d)", u.lower()) or [""])[-1]
    note(f"- downloading {newest}")
    t = time.time()
    zpath = Path("/tmp/nport.zip")
    with requests.get(newest, headers=SEC_UA, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(zpath, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    note(f"- {zpath.stat().st_size / 1e6:,.0f} MB in {time.time() - t:,.0f}s")
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            entry = {"size_mb": round(info.file_size / 1e6, 1)}
            if info.filename.lower().endswith((".tsv", ".txt", ".csv")):
                with z.open(info) as fh:
                    text = io.TextIOWrapper(fh, encoding="utf-8", errors="replace")
                    rows = [next(text) for _ in range(4)]
                delim = "\t" if "\t" in rows[0] else ","
                parsed = list(csv.reader(rows, delimiter=delim))
                entry["columns"] = parsed[0]
                entry["rows"] = [dict(zip(parsed[0], r)) for r in parsed[1:]]
            nport_schema[info.filename] = entry
            note(f"- `{info.filename}` {entry['size_mb']} MB; columns: {', '.join(entry.get('columns', []))}")
    save("nport_schema.json", {"zip": newest, "files": nport_schema})

# 2. OpenFIGI: one ISIN and one CUSIP for the same share, and one bond CUSIP
step("OpenFIGI v3 mapping")
jobs = [{"idType": "ID_ISIN", "idValue": "US0378331005"}, {"idType": "ID_CUSIP", "idValue": "037833100"},
        {"idType": "ID_ISIN", "idValue": "US037833DX52"}, {"idType": "ID_ISIN", "idValue": "XX0000000000"}]
r = requests.post("https://api.openfigi.com/v3/mapping", json=jobs, timeout=60)
note(f"- status {r.status_code}; rate headers: { {k: v for k, v in r.headers.items() if 'ratelimit' in k.lower()} }")
save("openfigi_mapping.json", {"status": r.status_code, "headers": dict(r.headers), "body": r.json() if r.ok else r.text})

# 3. GLEIF: one record, a batch filter, an ISIN filter, and the ISIN-to-LEI mapping file location
step("GLEIF")
base = "https://api.gleif.org/api/v1"
for name, url in {
    "gleif_record": f"{base}/lei-records/HWUPKR0MPOU8FGXBT394",
    "gleif_batch": f"{base}/lei-records?filter[lei]=HWUPKR0MPOU8FGXBT394,549300MLUDYVRQOOXS22&page[size]=200",
    "gleif_isin": f"{base}/lei-records?filter[isin]=US0378331005",
}.items():
    r = requests.get(url, timeout=60, headers={"Accept": "application/vnd.api+json"})
    note(f"- {name}: status {r.status_code}; rate headers: { {k: v for k, v in r.headers.items() if 'rate' in k.lower()} }")
    save(f"{name}.json", {"url": url, "status": r.status_code, "body": r.json() if r.ok else r.text})
for url in ["https://mapping.gleif.org/api/v2/isin-lei/latest", "https://mapping.gleif.org/api/v2/isin-lei",
            "https://www.gleif.org/en/lei-data/lei-mapping/download-isin-to-lei-relationship-files"]:
    r = requests.get(url, timeout=60)
    body = r.text[:3000]
    note(f"- {url}: status {r.status_code}, type {r.headers.get('content-type')}")
    found = sorted(set(re.findall(r'https://[^"\s]+isin[^"\s]*', body)))[:10]
    if found:
        note(f"  links: {found}")
    save("gleif_mapping_" + re.sub(r"\W+", "_", url[8:])[:60] + ".json", {"status": r.status_code, "body": body})

# 4. EDGAR ticker files
step("SEC EDGAR tickers")
for url in ["https://www.sec.gov/files/company_tickers.json", "https://www.sec.gov/files/company_tickers_exchange.json"]:
    r = requests.get(url, headers=SEC_UA, timeout=60)
    j = r.json() if r.ok else {}
    sample = dict(list(j.items())[:3]) if isinstance(j, dict) and "fields" not in j else {k: (v[:3] if isinstance(v, list) else v) for k, v in j.items()}
    note(f"- {url}: status {r.status_code}, {len(r.content) / 1e6:.1f} MB")
    save("edgar_" + url.rsplit("/", 1)[-1], {"status": r.status_code, "sample": sample})

(OUT / "README.md").write_text("# Probe results\n\nSaved by `scripts/probe.py` in GitHub Actions.\n" + "".join(notes))
print("\nprobe finished")
sys.exit(0)
