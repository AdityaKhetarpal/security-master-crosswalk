"""Why does the SEC answer 403 from GitHub Actions? Print status and the start of the reply for a few honest User-Agents."""
import requests

urls = ["https://www.sec.gov/files/company_tickers.json", "https://data.sec.gov/submissions/CIK0000320193.json",
        "https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets",
        "https://www.sec.gov/files/dera/data/form-n-port-data-sets/2026q3_nport.zip"]
agents = ["Aditya Khetarpal 80028073+AdityaKhetarpal@users.noreply.github.com",
          "security-master-crosswalk/1.0 (Aditya Khetarpal; https://github.com/AdityaKhetarpal/security-master-crosswalk)"]
ip = requests.get("https://api.ipify.org", timeout=20).text
print("runner ip", ip)
for ua in agents:
    for u in urls:
        r = requests.head(u, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=60, allow_redirects=True) if u.endswith(".zip") else \
            requests.get(u, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=60)
        import re as _re; t=_re.search(r'<title>(.*?)</title>', r.text, _re.S); body=_re.sub(r'<[^>]+>',' ',r.text); body=' '.join(body.split())
        print(f"{r.status_code} {u} | UA={ua[:40]} | title={t.group(1).strip() if t else ''} | {body[:600]}")
