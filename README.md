# Ad Performance Report Bot

A small Python command-line tool that reads **Google Ads** and **Meta Ads** CSV exports,
works out **CTR, CPC, CPL, CPA and ROAS**, and writes a short daily summary in Markdown
plus a campaign table in CSV.

An AI-written summary can be added, but it is **off by default**. The tool works fully without it.

All data in this repository is made-up sample data, marked "SAMPLE".

## Features

- Reads the standard CSV downloads from Google Ads and Meta Ads Manager.
  Skips title lines, totals lines, commas, currency signs and "--" cells.
- Combines both platforms into one report for one day.
- Shows numbers by platform, by campaign and for all platforms together.
- Shows "n/a" instead of a wrong number when something cannot be calculated
  (for example CPL when there were no leads).
- "Worth a look" notes, worked out by simple rules:
  - campaigns that spent money with no leads or conversions
  - the campaign with the best ROAS
  - campaigns above your target CPA, or below your minimum ROAS (optional settings)
- Optional AI summary: sends only the calculated totals (never the raw files) to an
  OpenAI-compatible API. If the call fails, the report is still written without it.
- Uses only the Python standard library. No packages are needed to run it.

## Setup

Needs Python 3.9 or newer.

```bash
git clone https://github.com/guptakuldeepji/ad-performance-report-bot.git
cd ad-performance-report-bot
cp .env.example .env      # optional: alert targets and AI settings
```

To run the tests you also need pytest: `pip install pytest`.

## Usage

```bash
python -m adreport --google samples/google_ads_sample.csv --meta samples/meta_ads_sample.csv
```

Options:

| Option | Meaning |
|---|---|
| `--google FILE` | Google Ads CSV export |
| `--meta FILE` | Meta Ads CSV export |
| `--date YYYY-MM-DD` | Day to report on. Default: the newest day in the files |
| `--out FOLDER` | Where to save the report. Default: `reports` |
| `--env FILE` | Settings file. Default: `.env` |

You can give one file or both. The tool prints the summary and saves:

- `reports/ad-report_<date>.md`: the daily summary
- `reports/ad-report_<date>_campaigns.csv`: one line per campaign, for Excel or Google Sheets

See [docs/sample-report.md](docs/sample-report.md) for the output made from the sample files.

### Exporting your own data

- **Google Ads:** Campaigns report, add the **Day** column, then Download > CSV.
  Google Ads has no standard "Leads" column. If you want CPL, add a custom column named `Leads`.
- **Meta Ads Manager:** Reports > Export table data > CSV, with breakdown by **Day**.
  Include the Leads, Purchases and Purchases conversion value columns if you use them.

Column names and cleaning rules are in [docs/columns.md](docs/columns.md).
Keep real exports in a `data/` folder; it is in `.gitignore` so they are not committed.

### Settings (.env)

| Setting | Meaning | Default |
|---|---|---|
| `TARGET_CPA` | Flag campaigns with a CPA above this | empty (off) |
| `MIN_ROAS` | Flag campaigns with a ROAS below this | empty (off) |
| `AI_SUMMARY` | `on` to add an AI summary | `off` |
| `AI_API_KEY` | Your API key (only if AI is on) | empty |
| `AI_API_URL` | OpenAI-compatible chat completions URL | OpenAI |
| `AI_MODEL` | Model name | `gpt-4o-mini` |

Never commit your `.env` file. It is listed in `.gitignore`.

## Project structure

```
adreport/
  metrics.py      CTR, CPC, CPL, CPA, ROAS (safe when dividing by zero)
  loaders.py      reads and cleans Google Ads and Meta Ads CSV files
  summary.py      adds up by platform and campaign, notes, Markdown and CSV output
  ai_summary.py   optional AI summary (off by default)
  settings.py     reads .env without extra packages
  __main__.py     command line
samples/          made-up Google Ads and Meta Ads exports
docs/             column rules and a sample report
tests/            31 pytest tests
```

## What was tested

- 31 automated tests pass (`python -m pytest`): every metric, divide-by-zero cases,
  number and date cleaning, title and totals lines, missing columns, files with a BOM,
  totals checked against hand sums, notes, settings, and the command line.
- The command line was run on the sample files for both days, with one platform only,
  and with bad input (missing file, no file given, a day not in the data).
- The AI part was run against a small local stand-in server to check the request and
  the reply handling, and with the server switched off to check the fallback.
  The tests use a fake API, so they never use the network.

## Not tested / limitations

- **Not tested with real exports downloaded from Google Ads or Meta Ads.** The sample files
  follow their usual column names, but the platforms change their exports from time to time.
- **The AI summary has not been tested with a real AI provider or a real API key.**
- Google Ads "CSV for Excel" downloads in UTF-16 are not supported; download plain CSV.
- Reports one day at a time; there is no week or month comparison yet.
- Money is shown as Rs. Files in different currencies are added together as they are,
  with no conversion.
- Meta "Results" columns are not read; use the Leads and Purchases columns instead.
- It does not connect to the Google Ads or Meta APIs; you export the CSV files yourself.
