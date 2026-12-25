"""Prepare a reproducible crop training CSV from real imported CropStatistic rows."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.models.tables import CropStatistic


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="backend/data/crop_training.csv")
    parser.add_argument("--minimum-rows", type=int, default=20)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        rows = (
            db.query(CropStatistic)
            .filter(
                CropStatistic.area.is_not(None),
                CropStatistic.production.is_not(None),
                CropStatistic.yield_value.is_not(None),
            )
            .order_by(CropStatistic.reference_year.asc(), CropStatistic.id.asc())
            .all()
        )
        if len(rows) < args.minimum_rows:
            print(
                f"Insufficient real training rows: {len(rows)} found; "
                f"{args.minimum_rows} required.",
                file=sys.stderr,
            )
            return 2

        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "district",
                    "taluk",
                    "village",
                    "crop",
                    "season",
                    "area",
                    "production",
                    "yield",
                    "reference_year",
                    "irrigation_available",
                ]
            )
            for row in rows:
                writer.writerow(
                    [
                        row.district,
                        row.taluk or "",
                        row.village or "",
                        row.crop,
                        row.season or "",
                        row.area,
                        row.production,
                        row.yield_value,
                        row.reference_year or "",
                        row.irrigation_available,
                    ]
                )
        print(f"Wrote {len(rows)} real rows to {output}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
