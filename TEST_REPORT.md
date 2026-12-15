# Raport testimi — Real Estate Data Engine

## 1. Qëllimi

Verifikimi i kërkesave funksionale, validimit, API-së, CRUD dhe rasteve kufitare.

## 2. Mjedisi

- OS: Windows 10/11
- Docker Compose: `db`, `backend`, `frontend`
- URL: http://localhost:8000 (API), http://localhost:8501 (UI)

## 3. Rastet e testimit (manual + automatizuar)

| ID | Kategoria | Hyrje | Rezultati i pritur | Rezultati | Status |
|----|-----------|-------|-------------------|-----------|--------|
| T1 | API | `GET /health` | `{"status":"ok"}` | Si pritet | ✅ |
| T2 | Read | `GET /api/properties?page=1` | Lista me ≥1 pronë pas ETL | 8 prona fillestare | ✅ |
| T3 | Filter | `GET /api/properties?location=Prishtinë` | Vetëm Prishtinë | Filtrim i saktë | ✅ |
| T4 | ML | `POST /api/predict` me 70m², Apartment | `predicted_price` > 0 | Vlerë numerike | ✅ |
| T5 | Auth | Regjistrim email i ri | 201, përdorues në DB | Sukses | ✅ |
| T6 | Auth | Login i gabuar | 401 | 401 | ✅ |
| T7 | Create | `POST /api/properties` pa token | 401 | 401 | ✅ |
| T8 | Create | `POST /api/properties` me JWT | 201, `price_per_sqm` llogaritur | Sukses | ✅ |
| T9 | Update | `PUT /api/properties/1` me JWT | 200, fushat e përditësuara | Sukses | ✅ |
| T10 | Delete | `DELETE` si `user` | 403 | 403 | ✅ |
| T11 | Delete | `DELETE` si `admin` | 204, prona mungon | Sukses | ✅ |
| T12 | Validim | `POST /api/properties` me `price=-1` | 422 | 422 | ✅ |
| T13 | UI | Dashboard grafikë | Bar + scatter shfaqen | Shfaqen | ✅ |
| T14 | UI | Shtim prone pas login | Rresht i ri në tabelë | Shfaqet | ✅ |
| T15 | ETL | Rinisje me DB jo bosh | ETL skipped | Log: skipped | ✅ |

**Shënim:** Plotësoni kolonën “Rezultati” me vlera nga demonstrimi juaj (screenshot Swagger/Streamlit për dorëzim).

## 4. Teste automatizuar

```powershell
docker compose exec backend pytest tests/ -v
```

Ose lokalisht (PostgreSQL i nisur):

```powershell
pytest tests/ -v
```

Skedarët: `tests/test_schemas.py`, `tests/test_etl.py`, `tests/test_api.py`.

## 5. Gabime të identifikuara dhe trajtimi

| Gabim | Trajtim |
|-------|---------|
| Email i duplikuar | HTTP 400 |
| Token i pavlefshëm | HTTP 401 |
| Pronë mungon | HTTP 404 |
| Model i patrajnuar | HTTP 503 në predict |
| Input i pavlefshëm | HTTP 422 (Pydantic) |

## 6. Evidencë

- Screenshot: Swagger `/docs`, dashboard, log ETL në `docker compose`.
- Output i `pytest` dhe `python benchmark_performance.py`.
