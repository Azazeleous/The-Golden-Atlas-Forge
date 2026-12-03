#!/usr/bin/env python3
"""Hourly GitHub candidate scout. Fetches metadata only; never downloads code."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import random
import urllib.parse
import urllib.request

CATEGORIES = (
    "tree-sitter parser incremental language grammar",
    "policy as code policy engine",
    "durable workflow orchestration",
    "agent graph orchestration human in the loop",
    "software supply chain provenance attestations",
    "static analysis polyglot code intelligence",
    "retrieval memory indexing",
    "accessibility automated audit",
)


def github_search(query: str, token: str | None) -> list[dict]:
    params = urllib.parse.urlencode({"q": query, "sort": "updated", "order": "desc", "per_page": 10})
    request = urllib.request.Request(
        "https://api.github.com/search/repositories?" + params,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Golden-Atlas-Forge-Scout/1.0",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return payload.get("items", [])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="GOLDEN_ATLAS_FORGE/reports")
    parser.add_argument("--categories", type=int, default=2)
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    rng = random.Random(now.strftime("%Y-%m-%dT%H"))
    count = max(1, min(args.categories, 4))
    chosen = rng.sample(CATEGORIES, count)
    token = os.environ.get("GITHUB_TOKEN")
    results: list[dict] = []
    errors: list[str] = []

    for category in chosen:
        try:
            for item in github_search(category, token):
                license_info = item.get("license") or {}
                results.append({
                    "name": item.get("full_name"),
                    "url": item.get("html_url"),
                    "description": item.get("description"),
                    "stars": item.get("stargazers_count"),
                    "language": item.get("language"),
                    "license_spdx": license_info.get("spdx_id"),
                    "license_url": license_info.get("url"),
                    "archived": item.get("archived"),
                    "pushed_at": item.get("pushed_at"),
                    "default_branch": item.get("default_branch"),
                    "topics": item.get("topics", []),
                    "retrieved_at": now.isoformat(),
                    "query_category": category,
                    "source_commit": None,
                    "note": "Metadata only; pin a commit and verify full license before adoption.",
                })
        except Exception as exc:  # report network/API errors; continue other categories
            errors.append(f"{category}: {type(exc).__name__}: {exc}")

    unique = {item["name"]: item for item in results if item.get("name")}
    ordered = sorted(unique.values(), key=lambda x: (x.get("stars") or 0, x.get("pushed_at") or ""), reverse=True)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "golden-atlas-candidates/v1",
        "generated_at": now.isoformat(),
        "categories": chosen,
        "candidate_count": len(ordered),
        "errors": errors,
        "candidates": ordered[:40],
    }
    (out / "candidates-latest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Golden Atlas — Candidate Scout",
        "",
        f"Generated: {now.isoformat()}",
        f"Candidates: {len(ordered[:40])}",
        "",
        "| Repository | Stars | Language | License | Last push |",
        "|---|---:|---|---|---|",
    ]
    for item in ordered[:40]:
        name = item.get("name") or "unknown"
        url = item.get("url") or ""
        lines.append(f"| [{name}]({url}) | {item.get('stars')} | {item.get('language')} | {item.get('license_spdx') or 'UNKNOWN'} | {item.get('pushed_at')} |")
    if errors:
        lines.extend(["", "## API / network errors", *[f"- {e}" for e in errors]])
    lines.extend(["", "> Metadata is a lead, not a license or security determination. No candidate code was downloaded or executed."])
    (out / "candidates-latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Scout complete: {len(ordered[:40])} candidates; {len(errors)} errors; categories={count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
