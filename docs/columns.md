# Column rules

The tool reads the standard CSV downloads from Google Ads and Meta Ads Manager.
For each field it looks for the column names below, in this order. Case does not matter.

| Field | Google Ads column | Meta Ads column |
|---|---|---|
| date | Day, Date | Day, Reporting starts, Date |
| campaign | Campaign | Campaign name, Campaign |
| impressions | Impr., Impressions | Impressions |
| clicks | Clicks | Link clicks, Clicks (all), Clicks |
| cost | Cost | Amount spent (INR), Amount spent, or Amount spent (any currency) |
| leads | Leads (a custom column you add) | Leads |
| conversions | Conversions | Purchases |
| conversion value | Conv. value, Conversion value | Purchases conversion value |

Required: date, campaign, impressions, clicks and cost. The others count as 0 when missing.

## How the file is cleaned

- Title lines above the header (Google Ads puts the report name and date range there) are skipped.
  The header is the first line that has a "Campaign" or "Campaign name" column.
- Totals lines ("Total" or "Total: Account") are skipped, so totals are not counted twice. A campaign named "Total Body Gym" is kept.
- Numbers may contain commas, ₹, Rs, INR, $ or %. Empty cells and "--" count as 0.
- Dates can be 2026-12-22, 22-12-2026, 22/12/2026, Dec 22, 2026 or 22 Dec 2026.

## Report one day

Export your reports with the **Day** column (segment by day). The tool reports on one day:
the day you give with `--date`, or the newest day in the files.

## How the metrics are worked out

| Metric | Formula | Shown as n/a when |
|---|---|---|
| CTR | clicks / impressions x 100 | no impressions |
| CPC | cost / clicks | no clicks |
| CPL | cost / leads | no leads |
| CPA | cost / conversions | no conversions |
| ROAS | conversion value / cost | no conversion value tracked, or no cost |

Platform and overall rows add up the raw numbers first and then work out the metric.
They do not average the campaign metrics.

## Adding other column names

If your export uses a different name, add it to `GOOGLE_COLUMNS` or `META_COLUMNS`
in `adreport/loaders.py`.
