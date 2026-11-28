"""The N-PORT step on tiny synthetic tables: latest filing per fund wins, placeholders are dropped, CUSIP-only holdings join
their ISIN, values convert to US dollars."""
import pandas as pd

from crosswalk import nport


def _tsv(folder, name, rows):
    pd.DataFrame(rows).to_csv(folder / f"{name}.tsv", sep="\t", index=False)


def test_holdings_and_securities(tmp_path):
    _tsv(tmp_path, "SUBMISSION", [
        {"ACCESSION_NUMBER": "A1", "FILING_DATE": "10-SEP-2026", "SUB_TYPE": "NPORT-P", "REPORT_DATE": "31-JUL-2026"},
        {"ACCESSION_NUMBER": "A2", "FILING_DATE": "20-SEP-2026", "SUB_TYPE": "NPORT-P/A", "REPORT_DATE": "31-JUL-2026"},  # amends A1
        {"ACCESSION_NUMBER": "B1", "FILING_DATE": "25-SEP-2026", "SUB_TYPE": "NPORT-P", "REPORT_DATE": "31-AUG-2026"},
    ])
    _tsv(tmp_path, "FUND_REPORTED_INFO", [
        {"ACCESSION_NUMBER": "A1", "SERIES_ID": "S1", "SERIES_NAME": "Fund One", "NET_ASSETS": "1000"},
        {"ACCESSION_NUMBER": "A2", "SERIES_ID": "S1", "SERIES_NAME": "Fund One", "NET_ASSETS": "1000"},
        {"ACCESSION_NUMBER": "B1", "SERIES_ID": "S2", "SERIES_NAME": "Fund Two", "NET_ASSETS": "1000"},
    ])
    base = {"ISSUER_TITLE": "Common", "ISSUER_TYPE": "CORP", "INVESTMENT_COUNTRY": "US", "EXCHANGE_RATE": "",
            "PAYOFF_PROFILE": "Long", "PERCENTAGE": ""}
    _tsv(tmp_path, "FUND_REPORTED_HOLDING", [
        {**base, "ACCESSION_NUMBER": "A1", "HOLDING_ID": "1", "ISSUER_NAME": "Old Co", "ISSUER_LEI": "", "ISSUER_CUSIP": "111111111",
         "ASSET_CAT": "EC", "CURRENCY_CODE": "USD", "CURRENCY_VALUE": "500"},                       # superseded by A2
        {**base, "ACCESSION_NUMBER": "A2", "HOLDING_ID": "2", "ISSUER_NAME": "Apple Inc", "ISSUER_LEI": "HWUPKR0MPOU8FGXBT394",
         "ISSUER_CUSIP": "037833100", "ASSET_CAT": "EC", "CURRENCY_CODE": "USD", "CURRENCY_VALUE": "100", "PERCENTAGE": "10"},
        {**base, "ACCESSION_NUMBER": "B1", "HOLDING_ID": "3", "ISSUER_NAME": "Apple Inc.", "ISSUER_LEI": "N/A",
         "ISSUER_CUSIP": "037833100", "ASSET_CAT": "EC", "CURRENCY_CODE": "USD", "CURRENCY_VALUE": "50"},   # CUSIP only
        {**base, "ACCESSION_NUMBER": "B1", "HOLDING_ID": "4", "ISSUER_NAME": "BAE Systems", "ISSUER_LEI": "",
         "ISSUER_CUSIP": "000000000", "ASSET_CAT": "EC", "CURRENCY_CODE": "GBP", "CURRENCY_VALUE": "800000", "EXCHANGE_RATE": "0.8",
         "PERCENTAGE": "8"},   # typed in pounds by mistake: 8% of $1,000 net assets is $80
        {**base, "ACCESSION_NUMBER": "B1", "HOLDING_ID": "5", "ISSUER_NAME": "Swap", "ISSUER_LEI": "", "ISSUER_CUSIP": "999999990",
         "ASSET_CAT": "DIR", "CURRENCY_CODE": "USD", "CURRENCY_VALUE": "10"},                      # derivative: out of scope
    ])
    _tsv(tmp_path, "IDENTIFIERS", [
        {"HOLDING_ID": "2", "IDENTIFIERS_ID": "x", "IDENTIFIER_ISIN": "US0378331005", "IDENTIFIER_TICKER": "AAPL"},
        {"HOLDING_ID": "4", "IDENTIFIERS_ID": "y", "IDENTIFIER_ISIN": "GB0002634946", "IDENTIFIER_TICKER": "BA."},
    ])
    data = nport.clean_identifiers(nport.holdings(tmp_path))
    assert set(data["holding_id"]) == {"2", "3", "4"}                       # amendment wins; derivative dropped
    secs = nport.securities(data).set_index("security_id")
    assert set(secs.index) == {"US0378331005", "GB0002634946"}            # the CUSIP-only Apple joins its ISIN
    assert secs.loc["US0378331005", "value_usd"] == 150
    assert secs.loc["US0378331005", "n_funds"] == 2
    assert secs.loc["US0378331005", "reported_lei"] == "HWUPKR0MPOU8FGXBT394"
    assert secs.loc["GB0002634946", "value_usd"] == 80                   # rebuilt from 8% of the fund's net assets
    assert pd.isna(secs.loc["GB0002634946", "cusip"])                     # 000000000 is a placeholder, not a CUSIP
