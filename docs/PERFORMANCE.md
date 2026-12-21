# Performanca dhe optimizimi

## Masat e implementuara

1. **Indekse B-Tree** në PostgreSQL (`schema.sql`):
   - `idx_properties_location`
   - `idx_properties_price`
   - `idx_properties_property_type`
   - `idx_properties_created_by_id`

2. **Pyetje e filtruar:** listimi i pronave filtrohet sipas `location`, `neighborhood`, `min_price`, `max_price` dhe faqëzohet (`LIMIT`/`OFFSET`).

3. **Lidhje DB:** `pool_pre_ping=True` në SQLAlchemy për rikonektim pas ndërprerjesh.

## Matje

Matjet u kryen më 21.12.2026 me `docker compose exec backend python benchmark_performance.py` (5 përsëritje, mesatare).

| Operacioni | Mesatarja | Min | Max |
|------------|-----------|-----|-----|
| `GET /health` | 19.53 ms | 9.67 ms | 49.97 ms |
| `GET /api/properties` (faqe 1, 50 rreshta) | 40.09 ms | 29.64 ms | 68.91 ms |
| `GET /api/properties?location=Prishtinë` | 46.99 ms | 33.51 ms | 74.14 ms |
| `POST /api/predict` | 1075.36 ms | 806.98 ms | 1397.00 ms |

Output i plotë: `docs/evidence/benchmark-docker-output.txt`.

`POST /api/predict` është më i ngadaltë sepse ngarkon modelin Random Forest nga disku dhe ndërton vektorin e tipareve.

## `EXPLAIN ANALYZE`

```text
Seq Scan on properties
  Filter: ((location)::text ~~* '%Prishtin%'::text)
  Rows Removed by Filter: 25
Execution Time: 1.620 ms
```

Me **34** rreshta PostgreSQL zgjedh **Seq Scan**. Kjo është e pritshme: indeksi B-Tree bëhet i dobishëm kur tabela rritet. Filtri `ILIKE '%tekst%'` gjithashtu nuk e përdor gjithmonë indeksin B-Tree. Evidenca: `docs/evidence/explain-location.txt`.

## Kufizime dhe shkallëzim

| Faktor | Kufizim aktual | Zgjerim i mundshëm |
|--------|----------------|---------------------|
| Dataset | 34 rreshta | Më shumë të dhëna → indekse më domethënëse |
| API | Një instancë uvicorn | Replika + load balancer |
| ML | Model në disk, ngarkim në predict | Cache modeli në memorie |
| DB | Një instancë PostgreSQL | Read replica, connection pooling i rregulluar |

Sistemi **nuk** deklarohet i shkallëzueshëm horizontal pa matje shtesë. Për lëndën mjafton analiza e mësipërme, indekset e arsyetuara dhe matja e kohës.
