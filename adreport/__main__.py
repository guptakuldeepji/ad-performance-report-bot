"""Command line: python -m adreport --google FILE --meta FILE [--date YYYY-MM-DD]"""

import argparse
import os
import sys

from .ai_summary import get_ai_summary
from .loaders import ReportFileError, load_report
from .settings import load_settings
from .summary import build_report, latest_date, to_markdown, write_campaign_csv


def main(argv=None):
    parser = argparse.ArgumentParser(description="Daily Google Ads + Meta Ads report from CSV exports.")
    parser.add_argument("--google", help="Google Ads CSV export")
    parser.add_argument("--meta", help="Meta Ads CSV export")
    parser.add_argument("--date", help="Day to report on, YYYY-MM-DD (default: latest day in the files)")
    parser.add_argument("--out", default="reports", help="Folder for the report files (default: reports)")
    parser.add_argument("--env", default=".env", help="Settings file (default: .env)")
    args = parser.parse_args(argv)

    if not args.google and not args.meta:
        parser.error("give at least one file with --google or --meta")

    try:
        rows = []
        if args.google:
            rows += load_report(args.google, "google")
        if args.meta:
            rows += load_report(args.meta, "meta")
        if not rows:
            raise ReportFileError("The files have no campaign rows.")
        settings = load_settings(args.env)
        day = args.date or latest_date(rows)
        report = build_report(rows, day, settings["target_cpa"], settings["min_roas"])
    except (ReportFileError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    ai_text = get_ai_summary(report, settings)
    os.makedirs(args.out, exist_ok=True)
    md_path = os.path.join(args.out, f"ad-report_{day}.md")
    csv_path = os.path.join(args.out, f"ad-report_{day}_campaigns.csv")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(to_markdown(report, ai_text))
    write_campaign_csv(report, csv_path)

    print(to_markdown(report, ai_text))
    print(f"Saved: {md_path}")
    print(f"Saved: {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
