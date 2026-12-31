# Project Volusia feed import (internal proving ground)

Importer: `scripts/import_volusia_feed.py`. Contract owner:
`ZQM-Computing/project-volusia` (`docs/consumer-contract.md`, feed
`project-volusia-indicators` v1, exporter `Tools/volusia_data/export_feed.py`).

## Boundary

The feed is **internal only**: no public page, route, or bulk
redistribution without a separate rights-cleared review. This repository
is public, so a real feed file and imported output must never be
committed here. The committed fixture
(`tests/fixtures/volusia-feed-synthetic.json`) is synthetic. Operators
run the importer locally against a feed exported from the private
pipeline artifact and keep the output outside this repo.

Every imported value must be displayed (where an internal display
exists) with its `source`, `vintage`, and `fetched_at` as-of. The
importer fails closed on missing provenance, count mismatch, duplicate
names, category drift, or unparseable timestamps.

## Usage

```bash
python scripts/import_volusia_feed.py --input <feed.json> --output <imported.json>
# prints a summary (counts, categories, sources, fetched_at range)
```

## Import proof receipt (2026-12-31)

First real import, run operator-locally (values not committed here):
pipeline run `53046881582` artifact `volusia-db-53046881582` from
project-volusia main `1738b303`; feed built from the refreshed DB and
imported with this importer.

- Indicators imported: **7** (Demographics 4, Climate 3)
- Sources: Census PEP, NOAA NCEI (ACS/BLS/BEA fetchers skipped in that
  run — source API keys not configured in the pipeline repo)
- `fetched_at` range: 2026-12-31T22:15:01Z to 2026-12-31T22:15:02Z
- Provenance present on 7/7 records; count and categories verified by
  the importer.

This proves the consumer import path. It does not authorize a public
display; that remains a separate rights-cleared review.
