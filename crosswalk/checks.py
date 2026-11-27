"""Check digits for the three identifier families. A wrong check digit means a typo, never a real security.

- ISIN (ISO 6166): 2-letter country + 9 characters + 1 check digit, Luhn over the digits after letters become numbers.
- CUSIP: 8 characters + 1 check digit, a weighted sum mod 10.
- LEI (ISO 17442): 18 characters + 2 check digits, ISO 7064 mod 97-10 (like an IBAN).
"""
import re

_ISIN = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")
_CUSIP = re.compile(r"^[A-Z0-9*@#]{8}[0-9]$")
_LEI = re.compile(r"^[A-Z0-9]{18}[0-9]{2}$")


def _char_value(c: str) -> int:
    """0-9 stay as they are; A=10 ... Z=35; CUSIP also uses * @ # for 36-38."""
    if c.isdigit():
        return int(c)
    if c.isalpha():
        return ord(c) - 55
    return {"*": 36, "@": 37, "#": 38}[c]


def isin_valid(isin: str | None) -> bool:
    if not isin or not _ISIN.match(isin):
        return False
    digits = "".join(str(_char_value(c)) for c in isin[:-1])   # letters become two digits each
    total = 0
    for i, d in enumerate(reversed(digits)):                  # Luhn: double every second digit from the right
        n = int(d) * (2 if i % 2 == 0 else 1)
        total += n // 10 + n % 10
    return (10 - total % 10) % 10 == int(isin[-1])


def cusip_valid(cusip: str | None) -> bool:
    if not cusip or not _CUSIP.match(cusip):
        return False
    total = 0
    for i, c in enumerate(cusip[:8]):
        v = _char_value(c) * (2 if i % 2 == 1 else 1)          # double every second character
        total += v // 10 + v % 10
    return (10 - total % 10) % 10 == int(cusip[-1])


def lei_valid(lei: str | None) -> bool:
    if not lei or not _LEI.match(lei):
        return False
    return int("".join(str(_char_value(c)) for c in lei)) % 97 == 1


def cusip_from_isin(isin: str | None) -> str | None:
    """US and Canadian ISINs carry the CUSIP in characters 3-11."""
    if isinstance(isin, str) and isin[:2] in ("US", "CA") and len(isin) == 12:
        return isin[2:11]
    return None
