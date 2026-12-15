# Performanca dhe optimizimi

## Masat e implementuara

1. **Indekse B-Tree** në PostgreSQL (`schema.sql`):
   - `idx_properties_location`
   - `idx_properties_price`
   - `idx_properties_property_type`

2. **Pyetje e optimizuar:** listimi me filtrim `location` përdor `ILIKE` mbi kolonën e indeksuar — redukton skanimin e plotë të tabelës në volume të mëdha.

3. **Lidhje DB:** `pool_pre_ping=True` në SQLAlchemy për rikonektim pas ndërprerjesh.

## Matje

Me sistemin nisur (`docker compose up`):

```powershell
docker compose exec backend python benchmark_performance.py
```

Ose lokalisht:

```powershell
$env:API_URL="http://localhost:8000"
python benchmark_performance.py
```

Skripti mat mesatarisht (ms) për:

- `GET /health`
- `GET /api/properties`
- `GET /api/properties?location=Prishtinë`
- `POST /api/predict`

**Vendosni rezultatet në tabelë në raportin e projektit** (screenshot output).

## Kufizime dhe shkallëzim

| Faktor | Kufizim aktual | Zgjerim i mundshëm |
|--------|----------------|---------------------|
| Dataset | ~8–100 rreshta | Më shumë të dhëna → indekse më domethënëse |
| API | Një instancë uvicorn | Replika + load balancer |
| ML | Model në disk, ngarkim në predict | Cache modeli në memorie |
| DB | Një instancë PostgreSQL | Read replica, connection pooling i rregulluar |

Sistemi **nuk** deklarohet i shkallëzueshëm horizontal pa matje shtesë; për lëndën mjafton analiza e mësipërme dhe indekset e arsyetuara.
