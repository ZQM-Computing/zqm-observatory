"""Entry point: python -m permit_intel {init,seed,ingest,monitor,...}."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
