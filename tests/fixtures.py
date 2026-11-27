"""A tiny made-up set of raw files with one security for each rule, so the SQL can be tested without any download.
These rows are synthetic test data, not market data."""
from pathlib import Path

import pandas as pd

from crosswalk.checks import cusip_valid, isin_valid, lei_valid


def make_lei(base18: str) -> str:
    """Add ISO 7064 check digits to an 18-character base."""
    num = int("".join(str(int(c, 36)) for c in base18 + "00"))
    return base18 + f"{98 - num % 97:02d}"


APPLE_LEI = "HWUPKR0MPOU8FGXBT394"
LEI_B = make_lei("TESTLEI00000000000")
LEI_C = make_lei("TESTLEI00000000001")
LEI_RETIRED = make_lei("TESTLEI00000000002")
LEI_MISSING = make_lei("TESTLEI00000000003")
LEI_LAPSED = make_lei("TESTLEI00000000004")

# (security_id, isin, issuer_name, reported_lei, figi results, mapped lei, expected reason)
CASES = [
    ("US0378331005", "US0378331005", "Apple Inc.", APPLE_LEI, [("BBG000B9XRY4", "BBG001S5N8V8", "APPLE INC", "US")] * 3, APPLE_LEI, None),
    ("US5949181045", "US5949181045", "Microsoft Corp", None, [], None, "no_figi"),
    ("US02079K3059", "US02079K3059", "Alphabet Inc", None, [("BBG009S39JX6", "BBG009S39JY5", "ALPHABET INC", "US"),
                                                            ("BBG009S3NB30", "BBG009S3NB21", "ALPHABET INC", "US")], None, "ambiguous_figi"),
    ("US0378331006", "US0378331006", "Typo Inc", None, [("BBG000000001", "BBG000000002", "TYPO INC", "US")], None, "invalid_check_digit"),
    ("US0231351067", "US0231351067", "Amazon.com Inc", LEI_MISSING, [("BBG000BVPV84", "BBG001S5PQL7", "AMAZON.COM INC", "US")], None, "reported_lei_not_in_gleif"),
    ("US88160R1014", "US88160R1014", "Tesla Inc", LEI_RETIRED, [("BBG000N9MNX3", "BBG001SQKGD7", "TESLA INC", "US")], None, "reported_lei_inactive"),
    ("US30303M1027", "US30303M1027", "Meta Platforms Inc", LEI_B, [("BBG000MM2P62", "BBG001SQ2Z10", "META PLATFORMS INC-CLASS A", "US")], LEI_C, "lei_disagreement"),
    ("US67066G1040", "US67066G1040", "Foo Bar Holdings", None, [("BBG000BBJQV0", "BBG001S5TZJ6", "NVIDIA CORP", "US")], None, "name_mismatch"),
    ("US037833DX52", "US037833DX52", "Apple Inc", APPLE_LEI, [("BBG00ZZZZZZ1", None, "APPLE INC", None)], APPLE_LEI, None),
    ("US4592001014", "US4592001014", "International Business Machines Corp", LEI_LAPSED,
     [("BBG000BLNNH6", "BBG001S5S399", "INTL BUSINESS MACHINES CORP", "US")], None, None),
]


def write(folder: Path) -> list[tuple[str, str | None]]:
    folder.mkdir(parents=True, exist_ok=True)
    uni, figi, status, mapping = [], [], [], []
    for rank, (sid, isin, name, lei, results, mapped, _) in enumerate(CASES, start=1):
        uni.append({"security_id": sid, "isin": isin, "cusip": isin[2:11], "ticker": None, "issuer_name": name,
                    "issuer_title": name, "reported_lei": lei, "n_reported_leis": int(lei is not None), "asset_cat": "EC",
                    "issuer_type": "CORP", "country": "US", "currency": "USD", "n_holdings": 10, "n_funds": 5,
                    "value_usd": 1e9 / rank, "value_rank": rank, "group": "top", "isin_check_ok": isin_valid(isin),
                    "cusip_check_ok": cusip_valid(isin[2:11]), "reported_lei_check_ok": lei_valid(lei) if lei else None})
        status.append({"security_id": sid, "id_type": "ID_ISIN", "id_value": isin, "n_results": len(results),
                       "message": None if results else "No identifier found."})
        for f, sc, fname, exch in results:
            figi.append({"security_id": sid, "figi": f, "name": fname, "ticker": "X", "exch_code": exch, "composite_figi": f,
                         "share_class_figi": sc, "security_type": "Common Stock", "security_type2": "Common Stock",
                         "market_sector": "Equity", "description": "X"})
        if mapped:
            mapping.append({"lei": mapped, "isin": isin})
    gleif = [{"lei": APPLE_LEI, "legal_name": "Apple Inc.", "registration_status": "ISSUED"},
             {"lei": LEI_B, "legal_name": "Meta Platforms, Inc.", "registration_status": "ISSUED"},
             {"lei": LEI_C, "legal_name": "Meta Platforms Technologies LLC", "registration_status": "ISSUED"},
             {"lei": LEI_RETIRED, "legal_name": "Tesla, Inc.", "registration_status": "RETIRED"},
             {"lei": LEI_LAPSED, "legal_name": "International Business Machines Corporation", "registration_status": "LAPSED"}]
    gleif = pd.DataFrame(gleif).assign(other_names="", country="US", jurisdiction="US", category="GENERAL",
                                       entity_status="ACTIVE", last_update="2026-01-01")
    pd.DataFrame(uni).to_parquet(folder / "universe.parquet", index=False)
    pd.DataFrame(figi).to_parquet(folder / "openfigi.parquet", index=False)
    pd.DataFrame(status).to_parquet(folder / "openfigi_status.parquet", index=False)
    pd.DataFrame(mapping, columns=["lei", "isin"]).to_parquet(folder / "gleif_isin_lei.parquet", index=False)
    gleif.to_parquet(folder / "gleif_lei.parquet", index=False)
    pd.DataFrame([{"cik": "0000320193", "name": "Apple Inc.", "ticker": "X", "exchange": "Nasdaq"}]).to_parquet(
        folder / "edgar_tickers.parquet", index=False)
    return [(c[0], c[6]) for c in CASES]
