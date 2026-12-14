import pandas as pd

from etl_pipeline import clean_and_transform


def test_clean_and_transform_computes_price_per_sqm():
    frame = pd.DataFrame(
        [
            {
                "title": "Test",
                "location": "Prishtinë",
                "price": 100000,
                "bedrooms": 2,
                "bathrooms": 1,
                "area_sqm": 50,
                "property_type": "Apartment",
            }
        ]
    )
    cleaned, report = clean_and_transform(frame)
    assert len(cleaned) == 1
    assert float(cleaned.iloc[0]["price_per_sqm"]) == 2000.0
    assert report["rows_after_cleaning"] == 1


def test_clean_and_transform_drops_duplicates():
    row = {
        "title": "Dup",
        "location": "Gjilan",
        "price": 50000,
        "bedrooms": 2,
        "bathrooms": 1,
        "area_sqm": 70,
        "property_type": "Apartment",
    }
    frame = pd.DataFrame([row, row])
    cleaned, report = clean_and_transform(frame)
    assert len(cleaned) == 1
    assert report["duplicates_removed"] == 1
