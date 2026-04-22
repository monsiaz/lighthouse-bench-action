#!/usr/bin/env python3
"""
Lighthouse batch audit runner for the lighthouse-bench-action GitHub Action.

Runs `lighthouse` CLI for each URL, collects scores, writes a JSON report,
optionally sets GitHub Action output variables, and pushes to Google Sheets
if credentials are provided.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional


def run_lighthouse(url: str, categories: list[str]) -> dict:
    """Run Lighthouse for a single URL and return the parsed JSON report."""
    cat_flags = ",".join(categories)
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = tmp.name

    cmd = [
        "lighthouse", url,
        "--output=json",
        f"--output-path={tmp_path}",
        f"--only-categories={cat_flags}",
        "--chrome-flags=--headless --no-sandbox --disable-gpu",
        "--quiet",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Lighthouse failed for {url}:\n{result.stderr}")

    with open(tmp_path) as f:
        data = json.load(f)
    Path(tmp_path).unlink(missing_ok=True)
    return data


def extract_scores(report: dict) -> dict:
    """Extract category scores (0–100) from a Lighthouse JSON report."""
    scores = {}
    cats = report.get("categories", {})
    for key, cat in cats.items():
        scores[key] = round((cat.get("score") or 0) * 100)
    return scores


def push_to_sheets(rows: list[dict], sheets_id: str, credentials_b64: str) -> None:
    """Push audit results to a Google Sheet (append rows)."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        print("[sheets] gspread not installed, skipping Sheets push.", file=sys.stderr)
        return

    creds_json = json.loads(base64.b64decode(credentials_b64).decode())
    scopes = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_info(creds_json, scopes=scopes)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(sheets_id)
    ws = sh.sheet1

    if ws.row_count <= 1:
        ws.append_row(["url", "performance", "seo", "best-practices", "accessibility", "run_at"])

    import datetime
    now = datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    for row in rows:
        ws.append_row([
            row["url"],
            row["scores"].get("performance", ""),
            row["scores"].get("seo", ""),
            row["scores"].get("best-practices", ""),
            row["scores"].get("accessibility", ""),
            now,
        ])
    print(f"[sheets] Pushed {len(rows)} rows to Sheets {sheets_id}")


def set_output(name: str, value: str) -> None:
    """Write a GitHub Actions output variable."""
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a") as f:
            f.write(f"{name}={value}\n")
    else:
        print(f"::set-output name={name}::{value}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls", required=True)
    parser.add_argument("--categories", default="performance,seo,best-practices,accessibility")
    parser.add_argument("--output", default="lighthouse-report.json")
    parser.add_argument("--fail-on-score", type=int, default=0)
    parser.add_argument("--sheets-id", default="")
    parser.add_argument("--google-credentials", default="")
    args = parser.parse_args()

    urls = [u.strip() for u in args.urls.split(",") if u.strip()]
    categories = [c.strip() for c in args.categories.split(",") if c.strip()]

    print(f"[lighthouse-bench] Auditing {len(urls)} URL(s)…")
    results = []
    failed_urls = []

    for url in urls:
        print(f"  → {url}")
        try:
            report = run_lighthouse(url, categories)
            scores = extract_scores(report)
            results.append({"url": url, "scores": scores})
            print(f"     {scores}")
        except Exception as exc:
            print(f"  ✗ Error: {exc}", file=sys.stderr)
            failed_urls.append(url)
            results.append({"url": url, "scores": {}, "error": str(exc)})

    # Write JSON report
    output_path = args.output
    with open(output_path, "w") as f:
        json.dump({"results": results}, f, indent=2)
    print(f"[lighthouse-bench] Report saved to {output_path}")

    # Compute avg performance
    perf_scores = [
        r["scores"].get("performance", 0)
        for r in results
        if "performance" in r.get("scores", {})
    ]
    avg_perf = round(sum(perf_scores) / len(perf_scores)) if perf_scores else 0

    # Set GitHub outputs
    set_output("report_path", output_path)
    set_output("avg_performance", str(avg_perf))

    # Optional Sheets push
    if args.sheets_id and args.google_credentials:
        push_to_sheets(results, args.sheets_id, args.google_credentials)

    # Fail threshold
    if args.fail_on_score > 0:
        below = [
            r for r in results
            if r.get("scores", {}).get("performance", 100) < args.fail_on_score
        ]
        if below:
            print(
                f"\n[lighthouse-bench] FAIL: {len(below)} URL(s) below performance threshold "
                f"({args.fail_on_score}):",
                file=sys.stderr,
            )
            for r in below:
                print(f"  {r['url']} → {r['scores'].get('performance')}", file=sys.stderr)
            sys.exit(1)

    print(f"\n[lighthouse-bench] Done. Avg performance: {avg_perf}/100")


if __name__ == "__main__":
    main()
