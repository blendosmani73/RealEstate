"""Matje kohësh për operacione përfaqësuese (kërkesa 2.7)."""
import os
import statistics
import time

import requests

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
RUNS = int(os.getenv("BENCHMARK_RUNS", "5"))


def timed(label: str, func, runs: int = RUNS) -> None:
    samples: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        func()
        samples.append(time.perf_counter() - start)
    avg_ms = statistics.mean(samples) * 1000
    print(f"{label}: avg={avg_ms:.2f} ms (n={runs}, min={min(samples)*1000:.2f}, max={max(samples)*1000:.2f})")


def main() -> None:
    print(f"API_URL={API_URL}\n")

    timed("GET /health", lambda: requests.get(f"{API_URL}/health", timeout=30).raise_for_status())
    timed(
        "GET /api/properties (page=1, size=50)",
        lambda: requests.get(
            f"{API_URL}/api/properties",
            params={"page": 1, "page_size": 50},
            timeout=30,
        ).raise_for_status(),
    )
    timed(
        "GET /api/properties?location=Prishtinë (indeks location)",
        lambda: requests.get(
            f"{API_URL}/api/properties",
            params={"location": "Prishtinë", "page": 1, "page_size": 50},
            timeout=30,
        ).raise_for_status(),
    )
    timed(
        "POST /api/predict",
        lambda: requests.post(
            f"{API_URL}/api/predict",
            json={
                "location": "Prishtinë",
                "bedrooms": 2,
                "bathrooms": 1,
                "area_sqm": 70,
                "property_type": "Apartment",
            },
            timeout=30,
        ).raise_for_status(),
    )

    print(
        "\nKoment: Indeksi B-Tree idx_properties_location është i arsyetuar për filtra sipas qytetit. "
        "Me dataset të vogël PostgreSQL mund të zgjedhë Seq Scan; efekti i indeksit rritet me mijëra rreshta. "
        "ILIKE '%tekst%' nuk e përdor gjithmonë indeksin B-Tree."
    )


if __name__ == "__main__":
    main()
