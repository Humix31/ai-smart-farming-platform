"""Validate a dataset file without importing it."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.data_import_service import preview_upload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument(
        "--dataset-type",
        choices=["census", "agriculture", "soil", "crop", "location"],
        required=True,
    )
    args = parser.parse_args()
    path = Path(args.file).expanduser().resolve()
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    try:
        result = preview_upload(path.name, path.read_bytes(), args.dataset_type)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not result["missing_required_columns"] else 2
    except Exception as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
