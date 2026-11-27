from crosswalk.checks import cusip_from_isin, cusip_valid, isin_valid, lei_valid


def test_isin():
    assert isin_valid("US0378331005")      # Apple
    assert isin_valid("GB0002634946")      # BAE Systems
    assert isin_valid("AU0000XVGZA3")      # letters inside the body
    assert not isin_valid("US0378331006")  # one digit off
    assert not isin_valid("US037833100")   # too short
    assert not isin_valid(None)


def test_cusip():
    assert cusip_valid("037833100")        # Apple
    assert cusip_valid("38259P508")        # Google class A (letter inside)
    assert not cusip_valid("037833101")
    assert not cusip_valid("03783310")


def test_lei():
    assert lei_valid("HWUPKR0MPOU8FGXBT394")   # Apple Inc.
    assert lei_valid("549300MLUDYVRQOOXS22")
    assert not lei_valid("HWUPKR0MPOU8FGXBT395")
    assert not lei_valid("N/A")


def test_cusip_inside_isin():
    assert cusip_from_isin("US0378331005") == "037833100"
    assert cusip_from_isin("GB0002634946") is None
