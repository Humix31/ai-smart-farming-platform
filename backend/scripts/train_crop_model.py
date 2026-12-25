"""Train a real crop-yield model only from the prepared real-data CSV."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestRegressor


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="backend/data/crop_training.csv")
    parser.add_argument("--output", default="backend/models/crop_yield_model.pkl")
    parser.add_argument("--metrics", default="backend/models/crop_yield_metrics.json")
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Training data not found: {input_path}", file=sys.stderr)
        return 2

    frame = pd.read_csv(input_path)
    required = {"district", "crop", "season", "area", "production", "yield"}
    missing = required - set(frame.columns)
    if missing:
        print(f"Missing columns: {sorted(missing)}", file=sys.stderr)
        return 2
    if len(frame) < 20:
        print("At least 20 real rows are required.", file=sys.stderr)
        return 2

    feature_columns = [
        "district",
        "taluk",
        "village",
        "crop",
        "season",
        "area",
        "production",
        "reference_year",
        "irrigation_available",
    ]
    target = "yield"
    available = [column for column in feature_columns if column in frame.columns]
    x = frame[available]
    y = frame[target]

    categorical = [column for column in available if frame[column].dtype == "object"]
    numeric = [column for column in available if column not in categorical]
    preprocessing = ColumnTransformer(
        [
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                categorical,
            ),
            ("numeric", SimpleImputer(strategy="median"), numeric),
        ]
    )
    model = Pipeline(
        [
            ("preprocessing", preprocessing),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=200,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=args.test_size,
        random_state=42,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = {
        "training_rows": len(frame),
        "test_rows": len(x_test),
        "mae": float(mean_absolute_error(y_test, predictions)),
        "r2": float(r2_score(y_test, predictions)),
        "feature_columns": available,
        "target": target,
        "model": "RandomForestRegressor",
        "random_seed": 42,
    }

    output_path = Path(args.output)
    metrics_path = Path(args.metrics)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
