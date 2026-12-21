# Arkitektura e sistemit

## Stili

Arkitekturë **e bazuar në shtresa** (3-tier) me **shërbime të ndara** në Docker Compose (UI, API, DB) — jo mikrosherbime të plota.

## Shtresat

```text
┌─────────────────────────────────────────────────────────┐
│  Prezantimi (frontend/app.py)                         │
│  Plotly, filtra, forma → HTTP/JSON                      │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│  Logjika & API (backend/main.py, auth.py, schemas.py)   │
│  Validim, JWT, CRUD, predict                            │
└───────────┬─────────────────────────────┬─────────────────┘
            │                             │
┌───────────▼───────────┐     ┌───────────▼───────────────┐
│  Procesim             │     │  Ruajtje                  │
│  etl_pipeline.py      │     │  PostgreSQL + schema.sql  │
│  ml_model.py          │     │  SQLAlchemy database.py   │
└───────────┬───────────┘     └───────────────────────────┘
            │
     data.csv (burim)
```

## Rrjedha e të dhënave

1. **Nisje backend:** CSV → ETL → `properties` → trajnimi ML → `models/price_model.joblib`
2. **Lexim:** Klienti → `GET /api/properties` → SQL me filtra/indekse
3. **Shkrim:** Klienti + JWT → `POST/PUT/DELETE` → validim Pydantic → SQLAlchemy ORM
4. **Parashikim:** `POST /api/predict` → ngarkim modeli → vektor tiparesh → çmim

## Zgjedhja e teknologjive (arsyeim i shkurtër)

| Teknologji | Arsye |
|------------|--------|
| PostgreSQL | Model relacionale, constraint-e, indekse (kërkesa lënde) |
| FastAPI | API REST, OpenAPI, validim Pydantic |
| Streamlit | Dashboard i shpejtë për analitikë |
| Pandas | ETL dhe agregime |
| Scikit-Learn | Random Forest për parashikim |
| Docker Compose | Riprodhueshmëri mjedisi dev/test |
| GitHub Actions | CI: pytest automatik në push/PR |

Kubernetes nuk u përdor: kompleksiteti i projektit mbulohet me Compose (3 shërbime). CI mbulon verifikimin automatik të API/ETL/validimit.

## Komponentët

| Modul | Përgjegësi |
|-------|------------|
| `backend/etl_pipeline.py` | Extract, transform, load |
| `backend/ml_model.py` | Trajnim dhe inferencë |
| `backend/main.py` | Endpoint-e, lifecycle |
| `frontend/app.py` | UI analitike |
| `backend/auth.py` | bcrypt, JWT, role admin |
