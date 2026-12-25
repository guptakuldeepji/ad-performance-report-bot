import csv
import io
import json
import os

import pytest

from adreport.__main__ import main
from adreport.ai_summary import build_prompt, get_ai_summary
from adreport.loaders import load_report
from adreport.settings import load_settings
from adreport.summary import build_report, latest_date, to_markdown

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


def sample_rows():
    return (load_report(os.path.join(SAMPLES, "google_ads_sample.csv"), "google")
            + load_report(os.path.join(SAMPLES, "meta_ads_sample.csv"), "meta"))


def test_latest_date():
    assert latest_date(sample_rows()) == "2026-12-22"


def test_totals_for_one_day_match_hand_sums():
    report = build_report(sample_rows(), "2026-12-22")
    google = [p for p in report["platforms"] if p["platform"] == "Google Ads"][0]
    meta = [p for p in report["platforms"] if p["platform"] == "Meta Ads"][0]
    assert google["cost"] == pytest.approx(5175 + 8640 + 8970 + 1800)
    assert meta["cost"] == pytest.approx(3610 + 4380 + 2000)
    assert report["overall"]["cost"] == pytest.approx(google["cost"] + meta["cost"])
    assert google["roas"] == pytest.approx((23100 + 2450 + 36000) / 24585)
    assert report["overall"]["leads"] == 21 + 6 + 28


def test_other_day_is_not_mixed_in():
    report = build_report(sample_rows(), "2026-12-21")
    assert len(report["campaigns"]) == 6


def test_unknown_day():
    with pytest.raises(ValueError):
        build_report(sample_rows(), "2020-01-01")


def test_notes_flag_spend_without_results_and_targets():
    report = build_report(sample_rows(), "2026-12-22", target_cpa=1500, min_roas=2)
    text = " ".join(report["notes"])
    assert "SAMPLE Display - Remarketing (Google Ads) spent" in text
    assert "Best ROAS: SAMPLE Search - Brand" in text
    assert "above the target" in text
    assert "below the minimum" in text


def test_markdown_shows_na_not_zero_for_lead_campaign():
    md = to_markdown(build_report(sample_rows(), "2026-12-22"))
    line = [l for l in md.splitlines() if l.startswith("| SAMPLE Lead Form")][0]
    assert line.rstrip().endswith("n/a |")
    assert "0.00x" not in md


def test_command_line_writes_files(tmp_path, capsys):
    code = main(["--google", os.path.join(SAMPLES, "google_ads_sample.csv"),
                 "--meta", os.path.join(SAMPLES, "meta_ads_sample.csv"),
                 "--out", str(tmp_path), "--env", str(tmp_path / "none.env")])
    assert code == 0
    assert (tmp_path / "ad-report_2026-12-22.md").exists()
    with open(tmp_path / "ad-report_2026-12-22_campaigns.csv") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 7


def test_command_line_bad_file(tmp_path, capsys):
    assert main(["--google", "missing.csv", "--out", str(tmp_path)]) == 1
    assert "File not found" in capsys.readouterr().err


def test_settings_from_env_file(tmp_path, monkeypatch):
    for key in ["TARGET_CPA", "MIN_ROAS", "AI_SUMMARY", "AI_API_KEY"]:
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / ".env"
    env.write_text("# comment\nTARGET_CPA=1200\nMIN_ROAS=\nAI_SUMMARY=on\n")
    s = load_settings(str(env))
    assert s["target_cpa"] == 1200
    assert s["min_roas"] is None
    assert s["ai_summary"] is True


def test_ai_is_off_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv("AI_SUMMARY", raising=False)
    s = load_settings(str(tmp_path / "none.env"))
    assert s["ai_summary"] is False

    def must_not_call(*args, **kwargs):
        raise AssertionError("network must not be used")

    report = build_report(sample_rows(), "2026-12-22")
    assert get_ai_summary(report, s, opener=must_not_call) is None


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_ai_summary_with_fake_api():
    seen = {}

    def fake_open(request, timeout):
        seen["body"] = json.loads(request.data)
        seen["auth"] = request.get_header("Authorization")
        reply = {"choices": [{"message": {"content": "- Brand search did well."}}]}
        return FakeResponse(json.dumps(reply).encode())

    settings = {"ai_summary": True, "ai_api_key": "test-key", "ai_api_url": "http://example.invalid",
                "ai_model": "test-model"}
    report = build_report(sample_rows(), "2026-12-22")
    assert get_ai_summary(report, settings, opener=fake_open) == "- Brand search did well."
    assert seen["auth"] == "Bearer test-key"
    assert "SAMPLE Search - Brand" in seen["body"]["messages"][0]["content"]


def test_ai_failure_falls_back(capsys):
    def broken(request, timeout):
        raise OSError("no network")

    settings = {"ai_summary": True, "ai_api_key": "k", "ai_api_url": "http://x", "ai_model": "m"}
    report = build_report(sample_rows(), "2026-12-22")
    assert get_ai_summary(report, settings, opener=broken) is None
    assert "failed" in capsys.readouterr().out


def test_prompt_has_no_raw_rows():
    prompt = build_prompt(build_report(sample_rows(), "2026-12-22"))
    assert "Reach" not in prompt
    assert "Do not invent numbers" in prompt
