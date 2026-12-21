# Raport testimi — Real Estate Data Engine

## 1. Qëllimi

Verifikimi i kërkesave funksionale, validimit, API-së, CRUD dhe rasteve kufitare.

## 2. Mjedisi

- Data e ekzekutimit: 21.12.2026
- OS: Windows 10/11
- Docker Compose: `db`, `backend`, `frontend`
- URL: http://localhost:8000 (API), http://localhost:8501 (UI)
- Databaza: PostgreSQL 16, `realestate_db` — 34 prona pas ETL

## 3. Rastet e testimit (manual + automatizuar)

| ID | Kategoria | Hyrje | Rezultati i pritur | Rezultati i marrë | Status |
|----|-----------|-------|-------------------|-------------------|--------|
| T1 | API | `GET /health` | `{"status":"ok"}` | `{"status":"ok"}` | ✅ |
| T2 | Read | `GET /api/properties?page=1` | Lista me ≥1 pronë pas ETL | `total=34` | ✅ |
| T3 | Filter | `GET /api/properties?location=Prishtinë` | Vetëm Prishtinë | 9 prona në Prishtinë | ✅ |
| T4 | ML | `POST /api/predict` 70 m², Apartment, Prishtinë | `predicted_price` > 0 | `73051.24 EUR` | ✅ |
| T5 | Auth | Regjistrim email i ri | 201 | 201 | ✅ |
| T6 | Auth | Login i gabuar | 401 | 401 | ✅ |
| T7 | Create | `POST /api/properties` pa token | 401 | 401 | ✅ |
| T8 | Create | `POST /api/properties` me JWT | 201, `price_per_sqm` i llogaritur | Mbuluar nga `test_crud_flow_with_roles` | ✅ |
| T9 | Update | `PUT /api/properties/{id}` me JWT të pronarit | 200 | Mbuluar nga testi CRUD | ✅ |
| T10 | Delete | `DELETE` si `user` | 403 | 403 (pytest) | ✅ |
| T11 | Delete | `DELETE` si `admin` | 204 | 204 (pytest) | ✅ |
| T12 | Validim | `POST /api/properties` me `price=-1` + JWT | 422 | 422 | ✅ |
| T13 | UI | Dashboard grafikë | Statistika + grafikë | Shfaqen; `docs/evidence/dashboard.png` | ✅ |
| T14 | UI | Lista e pronave | 34 rreshta | “Gjithsej: 34 prona”; `docs/evidence/properties.png` | ✅ |
| T15 | ETL | Rinisje me DB jo bosh | ETL skipped | Log: `skipped: True`, `existing_rows: 34` | ✅ |
| T16 | UI/ML | Parashikim në Streamlit (Ferizaj, Apartment, 70 m²) | Çmim i parashikuar | 66,760 EUR; `docs/evidence/predict.png` | ✅ |

## 4. Teste të automatizuara

```powershell
docker compose exec backend pytest tests/ -v
```

Rezultati i 21.12.2026: **10 passed**, 0 failed.

```text
tests/test_api.py::test_health PASSED
tests/test_api.py::test_list_properties PASSED
tests/test_api.py::test_predict PASSED
tests/test_api.py::test_crud_flow_with_roles PASSED
tests/test_etl.py::test_clean_and_transform_computes_price_per_sqm PASSED
tests/test_etl.py::test_clean_and_transform_drops_duplicates PASSED
tests/test_schemas.py::test_property_create_rejects_negative_price PASSED
tests/test_schemas.py::test_property_create_rejects_zero_area PASSED
tests/test_schemas.py::test_user_create_short_password PASSED
tests/test_schemas.py::test_predict_request_valid PASSED
```

Output i plotë: `docs/evidence/pytest-output.txt`.

## 5. Gabime të identifikuara dhe trajtimi

| Gabim | Trajtim |
|-------|---------|
| Email i duplikuar | HTTP 400 |
| Token i pavlefshëm / pa token | HTTP 401 |
| Pronë mungon | HTTP 404 |
| Përdorues pa privilegj | HTTP 403 |
| Model i patrajnuar | HTTP 503 në predict |
| Input i pavlefshëm (`price <= 0`, email pa `@`) | HTTP 422 (Pydantic) |
| Email `@test.local` në teste | U ndryshua në `@example.com` sepse `EmailStr` e refuzon `.local` |
| `pytest` pa `PYTHONPATH` | U shtua `backend/pytest.ini` dhe `PYTHONPATH=/app` |

## 6. Evidencë

| File | Përmbajtja |
|------|------------|
| `docs/evidence/dashboard.png` | Dashboard analitik |
| `docs/evidence/predict.png` | Parashikimi ML në UI |
| `docs/evidence/properties.png` | Lista me 34 prona |
| `docs/evidence/swagger.png` | API Swagger `/docs` |
| `docs/evidence/pytest-output.txt` | Rezultati pytest |
| `docs/evidence/benchmark-docker-output.txt` | Matjet e performancës |
| `docs/evidence/explain-location.txt` | `EXPLAIN ANALYZE` për filtrin e qytetit |
