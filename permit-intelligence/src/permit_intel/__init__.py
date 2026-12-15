"""ZQM Permit Intelligence -- permit/RAI monitoring platform.

ZQM is a portfolio pen name for Alex Zelenski, not an LLC or entity.
Demo data is labeled demo (is_demo=1) throughout.
"""
from .db import (add_document, connect, init_db, permit_history,
                 record_monitor_run, upsert_permit)

__version__ = "0.1.0"
__all__ = [
    "__version__", "connect", "init_db", "upsert_permit", "add_document",
    "record_monitor_run", "permit_history",
]
