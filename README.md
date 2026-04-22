# lighthouse-bench-action

[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-Lighthouse%20Bench-blue?logo=github)](https://github.com/marketplace/actions/lighthouse-bench)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Run **batch Lighthouse audits** across multiple URLs directly in your CI pipeline — outputs a structured JSON report and optionally pushes results to **Google Sheets** for historical tracking.

Built for SEO and web performance teams who need automated, reproducible performance monitoring.

## Usage

```yaml
- name: Lighthouse audit
  uses: monsiaz/lighthouse-bench-action@v1
  with:
    urls: "https://example.com,https://example.com/blog,https://example.com/about"
    categories: "performance,seo,best-practices,accessibility"
    output_path: "reports/lighthouse.json"
```

### With Google Sheets push

```yaml
- name: Lighthouse audit + Sheets
  uses: monsiaz/lighthouse-bench-action@v1
  with:
    urls: "https://example.com,https://example.com/blog"
    sheets_id: ${{ secrets.SHEETS_ID }}
    google_credentials: ${{ secrets.GOOGLE_CREDENTIALS_B64 }}
```

### Fail CI if performance drops below threshold

```yaml
- name: Lighthouse audit with quality gate
  uses: monsiaz/lighthouse-bench-action@v1
  with:
    urls: "https://example.com"
    fail_on_score: 80   # Fails if any URL scores below 80
```

## Inputs

| Input | Description | Required | Default |
|---|---|---|---|
| `urls` | Comma-separated URLs to audit | Yes | — |
| `categories` | Lighthouse categories | No | `performance,seo,best-practices,accessibility` |
| `output_path` | JSON report path | No | `lighthouse-report.json` |
| `sheets_id` | Google Sheets ID to push results to | No | — |
| `google_credentials` | Service account JSON (base64) | No | — |
| `fail_on_score` | Fail if performance below this score (0 = disabled) | No | `0` |

## Outputs

| Output | Description |
|---|---|
| `report_path` | Path to the generated JSON report |
| `avg_performance` | Average performance score across all URLs (0–100) |

## Full workflow example

```yaml
name: Weekly Lighthouse audit

on:
  schedule:
    - cron: "0 8 * * 1"  # every Monday at 8am
  workflow_dispatch:

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run audits
        id: audit
        uses: monsiaz/lighthouse-bench-action@v1
        with:
          urls: >-
            https://example.com,
            https://example.com/blog,
            https://example.com/contact
          fail_on_score: 75
          sheets_id: ${{ secrets.SHEETS_ID }}
          google_credentials: ${{ secrets.GOOGLE_CREDENTIALS_B64 }}

      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: lighthouse-report
          path: ${{ steps.audit.outputs.report_path }}

      - name: Print avg score
        run: echo "Avg performance ${{ steps.audit.outputs.avg_performance }}/100"
```

## Google Sheets setup

1. Create a Google Cloud service account with Sheets API access
2. Download the JSON key and base64-encode it:
   ```bash
   base64 -i service_account.json | tr -d '\n'
   ```
3. Add the result as a GitHub secret `GOOGLE_CREDENTIALS_B64`
4. Share your Google Sheet with the service account email

## Why automate Lighthouse?

Manual Lighthouse runs are one-off snapshots. Automating them in CI lets you:

- Catch regressions before they reach production
- Track performance trends over time in Sheets / Looker Studio
- Enforce performance budgets as part of your deployment gate
- Audit entire page typologies (home, blog, category, product) in one run

## License

MIT — [Simon Azoulay](https://github.com/monsiaz)
