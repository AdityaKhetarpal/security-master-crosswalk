"""Run the real dbt project on the synthetic fixture and check that each security gets the reason its case expects."""
import importlib
import os

import duckdb
import pytest


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("smc")
    os.environ["SMC_RAW_DIR"] = str(tmp / "raw")
    os.environ["SMC_WAREHOUSE"] = str(tmp / "warehouse.duckdb")
    from crosswalk import config, dbt_run
    importlib.reload(config)
    importlib.reload(dbt_run)
    from tests import fixtures
    expected = fixtures.write(tmp / "raw")
    dbt_run.run("build")
    return duckdb.connect(str(tmp / "warehouse.duckdb")), dict(expected)


def test_each_rule_gives_its_reason(warehouse):
    con, expected = warehouse
    got = dict(con.execute("select security_id, review_reason from crosswalk").fetchall())
    assert got == expected


def test_lapsed_lei_and_bond_resolve(warehouse):
    con, _ = warehouse
    rows = dict(con.execute("select security_id, figi from security_master").fetchall())
    assert rows["US037833DX52"] == "BBG00ZZZZZZ1"           # a bond: no share class, one FIGI
    assert "US4592001014" in rows                              # LAPSED is still the same entity


def test_conflicts_listed(warehouse):
    con, _ = warehouse
    kinds = {k for (k,) in con.execute("select distinct conflict from conflicts").fetchall()}
    assert "N-PORT LEI differs from GLEIF ISIN map" in kinds
    assert "ISIN maps to several share-class FIGIs" in kinds
    assert "reported LEI not found in GLEIF" in kinds
