import os

import pytest

from adreport.loaders import ReportFileError, load_report, to_date, to_number

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


def test_to_number_handles_export_formats():
    assert to_number("1,234") == 1234
    assert to_number("₹1,234.50") == 1234.5
    assert to_number("Rs 99") == 99
    assert to_number("12.5%") == 12.5
    assert to_number("--") == 0
    assert to_number("") == 0
    assert to_number(None) == 0


def test_to_number_rejects_text():
    with pytest.raises(ReportFileError):
        to_number("abc")


def test_to_date_formats():
    assert to_date("2026-12-22") == "2026-12-22"
    assert to_date("22/12/2026") == "2026-12-22"
    assert to_date("Dec 22, 2026") == "2026-12-22"
    with pytest.raises(ReportFileError):
        to_date("yesterday")


def test_google_sample_skips_title_and_total_lines():
    rows = load_report(os.path.join(SAMPLES, "google_ads_sample.csv"), "google")
    assert len(rows) == 7
    assert all(r["platform"] == "Google Ads" for r in rows)
    assert not any(r["campaign"].lower().startswith("total") for r in rows)
    brand = rows[0]
    assert brand["impressions"] == 2150
    assert brand["cost"] == 4650
    assert brand["conversion_value"] == 19800


def test_meta_sample_reads_currency_column_and_empty_cells():
    rows = load_report(os.path.join(SAMPLES, "meta_ads_sample.csv"), "meta")
    assert len(rows) == 6
    video = rows[-1]
    assert video["cost"] == 2000
    assert video["leads"] == 0 and video["conversions"] == 0


def test_meta_other_currency_column(tmp_path):
    path = tmp_path / "meta.csv"
    path.write_text("Campaign name,Day,Impressions,Link clicks,Amount spent (USD)\nX,2026-12-22,100,5,12.5\n")
    rows = load_report(str(path), "meta")
    assert rows[0]["cost"] == 12.5


def test_google_file_without_leads_column(tmp_path):
    path = tmp_path / "g.csv"
    path.write_text("Day,Campaign,Impr.,Clicks,Cost,Conversions\n2026-12-22,X,100,5,50,1\n")
    rows = load_report(str(path), "google")
    assert rows[0]["leads"] == 0
    assert rows[0]["conversion_value"] == 0


def test_missing_required_column(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("Day,Campaign,Clicks\n2026-12-22,X,5\n")
    with pytest.raises(ReportFileError, match="impressions"):
        load_report(str(path), "google")


def test_no_header_row(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("a,b,c\n1,2,3\n")
    with pytest.raises(ReportFileError, match="header"):
        load_report(str(path), "google")


def test_missing_file():
    with pytest.raises(ReportFileError, match="not found"):
        load_report("no-such-file.csv", "google")


def test_file_with_bom(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_bytes("\ufeffDay,Campaign,Impr.,Clicks,Cost\n2026-12-22,X,100,5,50\n".encode("utf-8"))
    rows = load_report(str(path), "google")
    assert rows[0]["date"] == "2026-12-22"


def test_campaign_name_starting_with_total_is_kept(tmp_path):
    path = tmp_path / "google.csv"
    path.write_text(
        "Day,Campaign,Impr.,Clicks,Cost\n"
        "2026-12-22,SAMPLE campaign,10,1,5\n"
        "2026-12-22,Total Body Gym,100,10,50\n"
        "2026-12-22,Total: Campaigns,110,11,55\n"
        "2026-12-22,Total,110,11,55\n",
        encoding="utf-8",
    )
    rows = load_report(str(path), "google")
    assert [row["campaign"] for row in rows] == ["SAMPLE campaign", "Total Body Gym"]
