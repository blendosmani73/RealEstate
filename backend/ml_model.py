import os

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session

from database import Property, SessionLocal

MODEL_PATH = os.getenv("MODEL_PATH", os.path.join("models", "price_model.joblib"))
CATEGORICAL_COLUMNS = ["location", "neighborhood", "property_type"]
NUMERIC_COLUMNS = ["bedrooms", "bathrooms", "area_sqm"]
FEATURE_COLUMNS = NUMERIC_COLUMNS + CATEGORICAL_COLUMNS


def _neighborhood_label(value) -> str:
    if value is None:
        return "Unknown"
    text = str(value).strip()
    return text if text else "Unknown"


def load_training_frame(db: Session) -> pd.DataFrame:
    rows = db.query(Property).all()
    records = [
        {
            "bedrooms": int(row.bedrooms),
            "bathrooms": int(row.bathrooms),
            "area_sqm": float(row.area_sqm),
            "location": row.location,
            "neighborhood": _neighborhood_label(row.neighborhood),
            "property_type": row.property_type,
            "price": float(row.price),
        }
        for row in rows
    ]
    return pd.DataFrame(records)


def train_model() -> dict:
    db = SessionLocal()
    try:
        frame = load_training_frame(db)
    finally:
        db.close()

    if len(frame) < 2:
        raise ValueError("Duhen së paku 2 prona në databazë për të trajnuar modelin.")

    features = pd.get_dummies(frame[FEATURE_COLUMNS], columns=CATEGORICAL_COLUMNS)
    target = frame["price"]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=6,
        random_state=42,
        n_jobs=1,
    )

    if len(frame) >= 10:
        x_train, x_test, y_train, y_test = train_test_split(
            features,
            target,
            test_size=0.2,
            random_state=42,
        )
        model.fit(x_train, y_train)
        r2 = float(model.score(x_test, y_test))
        mode = "train_test_split"
        note = "R2 është llogaritur mbi test set (20%)."
    else:
        model.fit(features, target)
        r2 = float(model.score(features, target))
        mode = "full_sample"
        note = (
            "R2 është llogaritur mbi të njëjtat të dhëna të trajnimit, "
            "sepse kampioni ka më pak se 10 rreshta."
        )

    directory = os.path.dirname(MODEL_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)

    artifact = {
        "model": model,
        "columns": list(features.columns),
        "rows": int(len(frame)),
        "r2": r2,
        "training_mode": mode,
        "note": note,
    }
    joblib.dump(artifact, MODEL_PATH)
    return {
        "rows": artifact["rows"],
        "r2": round(r2, 4),
        "training_mode": mode,
        "model_path": MODEL_PATH,
        "note": note,
    }


def predict_price(
    location: str,
    bedrooms: int,
    bathrooms: int,
    area_sqm: float,
    property_type: str,
    neighborhood: str | None = None,
) -> float:
    if not os.path.exists(MODEL_PATH):
        train_model()

    artifact = joblib.load(MODEL_PATH)
    model = artifact["model"]
    columns = artifact["columns"]

    row = pd.DataFrame(
        [
            {
                "bedrooms": int(bedrooms),
                "bathrooms": int(bathrooms),
                "area_sqm": float(area_sqm),
                "location": location.strip(),
                "neighborhood": _neighborhood_label(neighborhood),
                "property_type": property_type.strip(),
            }
        ]
    )
    encoded = pd.get_dummies(row, columns=CATEGORICAL_COLUMNS)
    encoded = encoded.reindex(columns=columns, fill_value=0)
    predicted = float(model.predict(encoded)[0])
    return round(max(predicted, 0.0), 2)


if __name__ == "__main__":
    print(train_model())
