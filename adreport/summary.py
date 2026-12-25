"""Combine rows, add metrics and write the short daily summary."""

import csv

from .metrics import add_metrics

NUMBER_FIELDS = ["impressions", "clicks", "cost", "leads", "conversions", "conversion_value"]


def latest_date(rows):
    """Return the newest date found in the rows."""
    return max(row["date"] for row in rows)


def add_up(rows, label_fields):
    """Group rows by the label fields and add up the numbers."""
    groups = {}
    for row in rows:
        key = tuple(row[field] for field in label_fields)
        if key not in groups:
            groups[key] = {field: row[field] for field in label_fields}
            groups[key].update({field: 0.0 for field in NUMBER_FIELDS})
        for field in NUMBER_FIELDS:
            groups[key][field] += row[field]
    return [add_metrics(group) for group in groups.values()]


def build_report(rows, day, target_cpa=None, min_roas=None):
    """Return a dict with campaign, platform and overall numbers for one day."""
    day_rows = [row for row in rows if row["date"] == day]
    if not day_rows:
        raise ValueError(f"No rows found for {day}")

    campaigns = add_up(day_rows, ["platform", "campaign"])
    campaigns.sort(key=lambda c: c["cost"], reverse=True)
    platforms = add_up(day_rows, ["platform"])
    platforms.sort(key=lambda p: p["platform"])
    overall = add_up([dict(row, all="All platforms") for row in day_rows], ["all"])[0]

    return {
        "date": day,
        "campaigns": campaigns,
        "platforms": platforms,
        "overall": overall,
        "notes": make_notes(campaigns, target_cpa, min_roas),
    }


def make_notes(campaigns, target_cpa=None, min_roas=None):
    """Plain-English points worth a look. Rules only, no guessing."""
    notes = []
    no_result = [c for c in campaigns if c["cost"] > 0 and c["leads"] == 0 and c["conversions"] == 0]
    for c in no_result:
        notes.append(f"{c['campaign']} ({c['platform']}) spent {money(c['cost'])} with no leads or conversions.")

    with_roas = [c for c in campaigns if c["roas"] is not None and c["conversion_value"] > 0]
    if with_roas:
        best = max(with_roas, key=lambda c: c["roas"])
        notes.append(f"Best ROAS: {best['campaign']} ({best['platform']}) at {fmt(best['roas'], 'x')}.")

    if target_cpa is not None:
        for c in campaigns:
            if c["cpa"] is not None and c["cpa"] > target_cpa:
                notes.append(
                    f"{c['campaign']} ({c['platform']}) CPA {money(c['cpa'])} is above the target of {money(target_cpa)}."
                )
    if min_roas is not None:
        for c in campaigns:
            if c["roas"] is not None and c["conversion_value"] > 0 and c["roas"] < min_roas:
                notes.append(
                    f"{c['campaign']} ({c['platform']}) ROAS {fmt(c['roas'], 'x')} is below the minimum of {fmt(min_roas, 'x')}."
                )
    return notes


def fmt(value, kind=""):
    """Format a metric for the report. None becomes 'n/a'."""
    if value is None:
        return "n/a"
    if kind == "%":
        return f"{value:.2f}%"
    if kind == "x":
        return f"{value:.2f}x"
    return f"{value:,.0f}"


def money(value):
    if value is None:
        return "n/a"
    return f"Rs {value:,.2f}"


def table_line(name, r):
    return (
        f"| {name} | {money(r['cost'])} | {fmt(r['impressions'])} | {fmt(r['clicks'])} | "
        f"{fmt(r['ctr'], '%')} | {money(r['cpc'])} | {fmt(r['leads'])} | {money(r['cpl'])} | "
        f"{fmt(r['conversions'])} | {money(r['cpa'])} | {fmt(r['roas'], 'x')} |"
    )


TABLE_HEAD = (
    "| Name | Spend | Impr. | Clicks | CTR | CPC | Leads | CPL | Conv. | CPA | ROAS |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|"
)


def to_markdown(report, ai_text=None):
    """Write the daily summary as Markdown text."""
    o = report["overall"]
    lines = [
        f"# Daily ad report: {report['date']}",
        "",
        f"Total spend {money(o['cost'])}, {fmt(o['clicks'])} clicks, "
        f"{fmt(o['leads'])} leads, {fmt(o['conversions'])} conversions, ROAS {fmt(o['roas'], 'x')}.",
        "",
        "## By platform",
        "",
        TABLE_HEAD,
    ]
    lines += [table_line(p["platform"], p) for p in report["platforms"]]
    lines.append(table_line("**All platforms**", o))
    lines += ["", "## By campaign (highest spend first)", "", TABLE_HEAD]
    lines += [table_line(f"{c['campaign']} ({c['platform']})", c) for c in report["campaigns"]]
    lines += ["", "## Worth a look", ""]
    lines += [f"- {note}" for note in report["notes"]] or ["- Nothing flagged."]
    if ai_text:
        lines += ["", "## AI summary", "", ai_text.strip()]
    lines += ["", "n/a means the number could not be calculated (for example, no clicks or no leads).", ""]
    return "\n".join(lines)


def write_campaign_csv(report, path):
    """Save the campaign table as a CSV file for Excel or Google Sheets."""
    fields = ["date", "platform", "campaign", "impressions", "clicks", "cost", "leads",
              "conversions", "conversion_value", "ctr", "cpc", "cpl", "cpa", "roas"]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        for c in report["campaigns"]:
            values = [report["date"]] + [c[f] for f in fields[1:]]
            writer.writerow(["" if v is None else (round(v, 4) if isinstance(v, float) else v) for v in values])
