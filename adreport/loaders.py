"""Read Google Ads and Meta Ads CSV exports into one simple row format.

Every row that comes out has the same keys:
    date, platform, campaign, impressions, clicks, cost,
    leads, conversions, conversion_value

The column names below are the ones the two ad platforms use in their
standard CSV downloads. If your export uses other names, add them to the
lists in GOOGLE_COLUMNS or META_COLUMNS.
"""

import csv
import re
from datetime import datetime

# For each field: the column names we accept, checked in order.
GOOGLE_COLUMNS = {
    "date": ["Day", "Date"],
    "campaign": ["Campaign"],
    "impressions": ["Impr.", "Impressions"],
    "clicks": ["Clicks"],
    "cost": ["Cost"],
    "leads": ["Leads"],  # not a standard column: a custom column you add yourself
    "conversions": ["Conversions"],
    "conversion_value": ["Conv. value", "Conversion value"],
}

META_COLUMNS = {
    "date": ["Day", "Reporting starts", "Date"],
    "campaign": ["Campaign name", "Campaign"],
    "impressions": ["Impressions"],
    "clicks": ["Link clicks", "Clicks (all)", "Clicks"],
    "cost": ["Amount spent (INR)", "Amount spent"],
    "leads": ["Leads"],
    "conversions": ["Purchases"],
    "conversion_value": ["Purchases conversion value"],
}

REQUIRED = ["date", "campaign", "impressions", "clicks", "cost"]
NUMBER_FIELDS = ["impressions", "clicks", "cost", "leads", "conversions", "conversion_value"]
DATE_FORMATS = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%b %d, %Y", "%B %d, %Y", "%d %b %Y"]


class ReportFileError(ValueError):
    """Raised when a CSV file cannot be read as an ad report."""


def to_number(text):
    """Turn '1,234', 'Rs 1,234.50', '12.5%', '--' or '' into a float."""
    if text is None:
        return 0.0
    cleaned = str(text).strip()
    for symbol in ["₹", "Rs.", "Rs", "INR", "$", ",", "%", " "]:
        cleaned = cleaned.replace(symbol, "")
    if cleaned in ("", "--", "-", "—"):
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        raise ReportFileError(f"Not a number: {text!r}")


def to_date(text):
    """Turn a date in a common export format into 'YYYY-MM-DD'."""
    cleaned = str(text).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ReportFileError(f"Unknown date format: {text!r}")


def find_column(headers, names):
    """Return the first header that matches one of the names (case does not matter)."""
    lowered = {h.strip().lower(): h for h in headers}
    for name in names:
        if name.lower() in lowered:
            return lowered[name.lower()]
    # Meta puts the currency in the cost column name, e.g. "Amount spent (USD)".
    for name in names:
        for header in headers:
            if header.strip().lower().startswith(name.lower() + " ("):
                return header
    return None


def is_totals_line(name):
    """True for 'Total' and 'Total: Account', but not for a campaign named 'Total Body Gym'."""
    return re.match(r"totals?\s*(:|-|$)", name.strip().lower()) is not None


def read_rows(path):
    """Read a CSV file and skip the title lines some exports put above the header."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            lines = list(csv.reader(handle))
    except FileNotFoundError:
        raise ReportFileError(f"File not found: {path}")
    except UnicodeDecodeError:
        raise ReportFileError(f"{path} is not a UTF-8 CSV file. Download it again as plain CSV.")

    for index, line in enumerate(lines):
        cells = [cell.strip().lower() for cell in line]
        if any(cell in ("campaign", "campaign name") for cell in cells):
            headers = [cell.strip() for cell in line]
            return headers, lines[index + 1:]
    raise ReportFileError(f"No header row with a 'Campaign' column found in {path}")


def load_report(path, platform):
    """Load one export file. platform is 'google' or 'meta'."""
    columns = GOOGLE_COLUMNS if platform == "google" else META_COLUMNS
    headers, data_lines = read_rows(path)

    found = {field: find_column(headers, names) for field, names in columns.items()}
    missing = [field for field in REQUIRED if found[field] is None]
    if missing:
        raise ReportFileError(f"{path} is missing columns for: {', '.join(missing)}")

    rows = []
    for line in data_lines:
        if not any(cell.strip() for cell in line):
            continue  # blank line
        record = dict(zip(headers, line))
        campaign = record.get(found["campaign"], "").strip()
        if not campaign or is_totals_line(campaign):
            continue
        row = {
            "date": to_date(record.get(found["date"], "")),
            "platform": "Google Ads" if platform == "google" else "Meta Ads",
            "campaign": campaign,
        }
        for field in NUMBER_FIELDS:
            column = found[field]
            row[field] = to_number(record.get(column)) if column else 0.0
        rows.append(row)
    return rows
