"""Import an official CSV, XLSX, or ZIP dataset through the validated pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import Base, SessionLocal, engine
from app.services.data_import_service import import_upload, preview_upload


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="CSV, XLSX, or ZIP file")
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--source-organization", required=True)
    parser.add_argument("--source-url")
    parser.add_argument("--reference-year", type=int)
    parser.add_argument("--geographic-level", default="district")
    parser.add_argument(
        "--dataset-type",
        choices=["census", "agriculture", "soil", "crop", "location"],
        required=True,
    )
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--license-information")
    parser.add_argument("--description")
    parser.add_argument("--methodology")
    parser.add_argument("--preview", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = Path(args.file).expanduser().resolve()
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    content = path.read_bytes()
    if args.preview:
        try:
            print(json.dumps(
                preview_upload(path.name, content, args.dataset_type),
                ensure_ascii=False,
                indent=2,
            ))
            return 0
        except Exception as exc:
            print(f"Preview failed: {exc}", file=sys.stderr)
            return 2

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        dataset, import_record = import_upload(
            db,
            actor_user_id=None,
            file_name=path.name,
            content=content,
            dataset_name=args.dataset_name,
            source_organization=args.source_organization,
            source_url=args.source_url,
            reference_year=args.reference_year,
            geographic_level=args.geographic_level,
            dataset_type=args.dataset_type,
            dataset_version=args.dataset_version,
            license_information=args.license_information,
            description=args.description,
            methodology=args.methodology,
        )
        print(
            json.dumps(
                {
                    "dataset_id": dataset.id,
                    "dataset_name": dataset.dataset_name,
                    "dataset_version": dataset.dataset_version,
                    "record_count": dataset.record_count,
                    "accepted_count": import_record.accepted_count,
                    "rejected_count": import_record.rejected_count,
                    "status": import_record.status,
                },
                indent=2,
            )
        )
        return 0
    except Exception as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
