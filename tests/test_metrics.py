import pytest

from adreport.metrics import add_metrics, cpa, cpc, cpl, ctr, roas, safe_divide


def test_ctr_is_a_percent():
    assert ctr(50, 1000) == pytest.approx(5.0)


def test_cpc_cpl_cpa():
    assert cpc(1000, 50) == pytest.approx(20.0)
    assert cpl(1000, 4) == pytest.approx(250.0)
    assert cpa(1000, 2) == pytest.approx(500.0)


def test_roas():
    assert roas(2500, 1000) == pytest.approx(2.5)


def test_zero_bottom_gives_none():
    assert safe_divide(10, 0) is None
    assert ctr(5, 0) is None
    assert cpc(100, 0) is None
    assert cpl(100, 0) is None
    assert cpa(100, 0) is None
    assert roas(100, 0) is None


def test_add_metrics_does_not_change_input():
    row = {"impressions": 1000, "clicks": 50, "cost": 1000, "leads": 4,
           "conversions": 2, "conversion_value": 2500}
    result = add_metrics(row)
    assert "ctr" not in row
    assert result["ctr"] == pytest.approx(5.0)
    assert result["roas"] == pytest.approx(2.5)


def test_roas_is_none_when_no_value_tracked():
    row = {"impressions": 1000, "clicks": 50, "cost": 1000, "leads": 4,
           "conversions": 0, "conversion_value": 0}
    assert add_metrics(row)["roas"] is None
