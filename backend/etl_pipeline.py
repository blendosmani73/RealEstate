import argparse
import os

import pandas as pd
from sqlalchemy.orm import Session

from database import Property, SessionLocal

CSV_PATH = os.getenv("CSV_PATH", "data.csv")
REQUIRED_COLUMNS = [
    "title",
    "location",
    "price",
    "bedrooms",
    "bathrooms",
    "area_sqm",
    "property_type",
]


def clean_and_transform(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Kolona që mungojnë në CSV: {missing}")

    report: dict = {"input_rows": int(len(df))}
    frame = df[REQUIRED_COLUMNS].copy()
    if "neighborhood" in df.columns:
        frame["neighborhood"] = df["neighborhood"]
    else:
        frame["neighborhood"] = pd.NA

    for column in ["title", "location", "property_type", "neighborhood"]:
        frame[column] = frame[column].astype("string").str.strip()
        frame[column] = frame[column].replace({"": pd.NA, "nan": pd.NA, "<NA>": pd.NA})

    for column in ["price", "bedrooms", "bathrooms", "area_sqm"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    before_dedup = len(frame)
    frame = frame.drop_duplicates()
    report["duplicates_removed"] = int(before_dedup - len(frame))

    frame = frame.dropna(subset=["title", "location", "price", "area_sqm", "property_type"])

    bedrooms_median = frame["bedrooms"].median()
    bathrooms_median = frame["bathrooms"].median()
    if pd.isna(bedrooms_median):
        bedrooms_median = 0
    if pd.isna(bathrooms_median):
        bathrooms_median = 1

    report["missing_bedrooms_filled"] = int(frame["bedrooms"].isna().sum())
    report["missing_bathrooms_filled"] = int(frame["bathrooms"].isna().sum())
    frame["bedrooms"] = frame["bedrooms"].fillna(bedrooms_median).round().astype(int)
    frame["bathrooms"] = frame["bathrooms"].fillna(bathrooms_median).round().astype(int)

    frame = frame[
        (frame["price"] > 0)
        & (frame["area_sqm"] > 0)
        & (frame["bedrooms"] >= 0)
        & (frame["bathrooms"] >= 0)
    ].copy()

    frame["price_per_sqm"] = (frame["price"] / frame["area_sqm"]).round(2)
    frame = frame.reset_index(drop=True)
    report["rows_after_cleaning"] = int(len(frame))
    return frame, report


def load_properties(frame: pd.DataFrame, force: bool) -> int:
    db: Session = SessionLocal()
    try:
        if force:
            db.query(Property).delete()
        records = [
            Property(
                title=str(row["title"]),
                location=str(row["location"]),
                price=float(row["price"]),
                bedrooms=int(row["bedrooms"]),
                bathrooms=int(row["bathrooms"]),
                area_sqm=float(row["area_sqm"]),
                price_per_sqm=float(row["price_per_sqm"]),
                property_type=str(row["property_type"]),
                neighborhood=(
                    None
                    if pd.isna(row.get("neighborhood"))
                    else str(row["neighborhood"]).strip()
                    or None
                ),
            )
            for row in frame.to_dict(orient="records")
        ]
        db.add_all(records)
        db.commit()
        return len(records)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def run_etl(csv_path: str | None = None, force: bool = False) -> dict:
    path = csv_path or CSV_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"Nuk u gjet skedari i të dhënave: {path}")

    db = SessionLocal()
    try:
        existing = db.query(Property).count()
    finally:
        db.close()

    if existing > 0 and not force:
        return {
            "skipped": True,
            "rows_loaded": 0,
            "existing_rows": int(existing),
            "message": "Tabela properties nuk është bosh. ETL u anashkalua. Përdorni --force për ringarkim.",
        }

    raw = pd.read_csv(path, encoding="utf-8-sig")
    cleaned, report = clean_and_transform(raw)
    loaded = load_properties(cleaned, force=force)
    report["skipped"] = False
    report["rows_loaded"] = loaded
    report["message"] = f"U ngarkuan {loaded} prona në PostgreSQL."
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ETL për pronat e pasurive të paluajtshme")
    parser.add_argument("--csv", default=CSV_PATH, help="Shtegu i data.csv")
    parser.add_argument("--force", action="store_true", help="Fshin pronat ekzistuese dhe i ringarkon")
    args = parser.parse_args()
    print(run_etl(csv_path=args.csv, force=args.force))
