"""Canonical schema file access."""

from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("canonical.sql")
SCHEMA = SCHEMA_PATH.read_text(encoding="utf-8")