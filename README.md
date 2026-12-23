# lighthouse-bench-action

Composite GitHub Action that runs Lighthouse on a list of URLs, writes the category scores to one JSON file and can fail the job below a performance score.

Page: https://lighthouse-bench.azcode.tech

## Input and output

Inputs:

- `urls` (required): comma-separated URLs
- `categories`: Lighthouse categories, default `performance,seo,best-practices,accessibility`
- `output_path`: report path, default `lighthouse-report.json`
- `fail_on_score`: fail when a URL scores below this performance value, default `0` (off)
- `sheets_id`, `google_credentials`: Google Sheet ID and base64 service account JSON, both optional

Outputs: `report_path` and `avg_performance` (mean performance score, 0 to 100).

## Stack and requirements

- Node.js 20 and `lighthouse@12`, installed by the action; Google Chrome, installed by the action on Linux runners
- Python 3 from the runner, standard library only for the audit (`src/run_audits.py`)
- Sheets push: `gspread` and `google-auth` (`requirements.txt`), a Google service account with access to the sheet, passed through a repository secret

## Run

```yaml
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - id: audit
        uses: monsiaz/lighthouse-bench-action@v1.0.0
        with:
          urls: "https://example.com,https://example.com/blog"
          fail_on_score: 75
      - uses: actions/upload-artifact@v4
        with:
          name: lighthouse-report
          path: ${{ steps.audit.outputs.report_path }}
```

To append the scores to a sheet, install the two libraries in an earlier step (`pip install gspread google-auth`), then pass `sheets_id` and `google_credentials: ${{ secrets.GOOGLE_CREDENTIALS_B64 }}`. Encode the key with `base64 -i service_account.json | tr -d '\n'`.

## Result

The report has this shape, one entry per URL, scores from 0 to 100:

```json
{
  "results": [
    { "url": "https://example.com", "scores": { "performance": 0, "seo": 0, "best-practices": 0, "accessibility": 0 } }
  ]
}
```

A URL that Lighthouse could not audit gets empty `scores` and an `error` field. The Sheets push appends one row per URL: `url`, `performance`, `seo`, `best-practices`, `accessibility`, `run_at`.

## Limits

- The only tag is `v1.0.0`. There is no moving `v1` tag.
- The action does not install `gspread`. Without it, the Sheets push prints a notice and skips.
- `fail_on_score` reads the performance score only, and a URL whose audit failed does not trip it.
- One Lighthouse run per URL, so scores vary from run to run.

## Licence

MIT, see `LICENSE`.
