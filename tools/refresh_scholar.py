"""Refresh the public citation snapshot using the SerpApi Google Scholar Author API."""

import argparse
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

AUTHOR = "xzebx3MAAAAJ"
METRICS = ("citations", "h_index", "i10_index")


def count(value):
    if type(value) is int and 0 <= value <= 1_000_000_000:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}", value):
        return int(value)
    raise ValueError("Invalid citation value")


def snapshot(result, now):
    if result["search_metadata"]["status"] != "Success" or result["search_parameters"]["author_id"] != AUTHOR:
        raise ValueError("No successful result for the configured profile")
    cited_by = result["cited_by"]
    table = {key.replace("-", "_"): values for row in cited_by["table"] for key, values in row.items()}
    since_keys = {key for key in table["citations"] if re.fullmatch(r"since_[0-9]{4}", key)}
    if len(since_keys) != 1:
        raise ValueError("Missing or ambiguous recent citation period")
    since_key = since_keys.pop()
    since = int(since_key.split("_")[1])
    if not 1900 <= since <= now.year:
        raise ValueError("Invalid recent citation period")

    metrics = {key: [count(table[key]["all"]), count(table[key][since_key])] for key in METRICS}
    if not metrics["citations"][0] or any(recent > total for total, recent in metrics.values()):
        raise ValueError("Invalid citation metric totals")
    annual = {}
    for entry in cited_by["graph"]:
        year, citations = count(entry["year"]), count(entry["citations"])
        if not 1900 <= year <= now.year or year in annual or citations > metrics["citations"][0]:
            raise ValueError("Invalid annual citation series")
        annual[year] = citations
    if not annual:
        raise ValueError("Missing annual citation series")
    return {
        "updated": now.date().isoformat(),
        "since": since,
        "metrics": metrics,
        "annual": [{"year": year, "citations": annual[year]} for year in sorted(annual)[-8:]],
    }


def write_snapshot(path, data):
    # Keep the existing snapshot visible until the validated replacement is complete.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(data, file, indent=2)
            file.write("\n")
            file.flush()
            os.fchmod(file.fileno(), 0o644)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    key = os.environ.get("SERPAPI_API_KEY")
    if not key:
        parser.exit(1, "SERPAPI_API_KEY is required; snapshot unchanged.\n")
    query = urlencode({"engine": "google_scholar_author", "author_id": AUTHOR, "hl": "en", "api_key": key})
    try:
        with urlopen("https://serpapi.com/search.json?" + query, timeout=25) as response:
            data = snapshot(json.load(response), datetime.now(timezone.utc))
        write_snapshot(options.output, data)
    except HTTPError as error:
        parser.exit(1, f"Scholar API returned HTTP {error.code}; snapshot unchanged.\n")
    except (URLError, OSError, ValueError, TypeError, KeyError, AttributeError):
        parser.exit(1, "Scholar refresh failed; snapshot unchanged.\n")


if __name__ == "__main__":
    main()
