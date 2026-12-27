"""Check how close the .bibo extension is to GitHub Linguist's usage threshold.

Usage:
    python tools/check_linguist_usage.py
    python tools/check_linguist_usage.py --json

Linguist requires at least 2000 files per extension indexed by GitHub Code
Search in the last year, excluding forks, with a reasonable spread across
different owners and repositories. The search query is
``extension:bibo NOT is:fork``. A token is read from GITHUB_TOKEN or GH_TOKEN,
or from the local git credential helper; it is never printed.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

QUERY = "extension:bibo NOT is:fork"
DEFAULT_THRESHOLD = 2000


def get_token() -> str | None:
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()
    try:
        result = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            text=True,
            capture_output=True,
            timeout=20,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    for line in result.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return None


def search(query: str) -> dict:
    token = get_token()
    if not token:
        raise RuntimeError(
            "GitHub code search needs a token. Set GITHUB_TOKEN/GH_TOKEN or sign in with git credential."
        )
    url = "https://api.github.com/search/code?q=" + urllib.parse.quote(query) + "&per_page=100"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "bibo-linguist-usage",
    }
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"GitHub search failed with HTTP {error.code}: {body}") from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Track .bibo usage for github/linguist.")
    parser.add_argument("--query", default=QUERY, help=f"GitHub code search query (default: {QUERY})")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD, help="required indexed files")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)

    try:
        data = search(args.query)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    total = int(data.get("total_count", 0))
    items = data.get("items", []) or []
    owners = sorted({(item.get("repository") or {}).get("owner", {}).get("login", "") for item in items} - {""})
    repos = sorted({(item.get("repository") or {}).get("full_name", "") for item in items} - {""})
    percent = (total / args.threshold * 100.0) if args.threshold else 0.0
    report = {
        "query": args.query,
        "indexed_files": total,
        "threshold": args.threshold,
        "percent_of_threshold": round(percent, 1),
        "threshold_met": total >= args.threshold,
        "sampled_owners": owners,
        "sampled_repositories": repos,
        "search_url": "https://github.com/search?q=" + urllib.parse.quote_plus(args.query) + "&type=code",
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print(f"Linguist usage for {args.query!r}")
    print(f"  indexed files, last year, no forks: {total}")
    print(f"  required for a new extension:       {args.threshold} ({percent:.1f}%)")
    print(f"  unique owners in sampled results:   {len(owners)} {owners[:10]}")
    print(f"  unique repositories in sample:      {len(repos)} {repos[:10]}")
    print(f"  search: {report['search_url']}")
    if total >= args.threshold:
        print("  status: threshold met; prepare and open the github/linguist pull request.")
    else:
        print(f"  status: {args.threshold - total} more indexed files needed; keep genuine usage growing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
