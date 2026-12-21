# Burimi i të dhënave — `backend/data.csv`

## Përshkrimi

Skedari `backend/data.csv` përmban **të dhëna sintetike** të krijuara për projektin akademik **Real Estate Data Engine**, me fokus në qytete të Kosovës (Prishtinë, Prizren, Pejë, Ferizaj, Gjakovë, Gjilan).

## Formati

- **Format:** CSV, UTF-8
- **Vëllimi:** 34 rreshta të dhënash (+ header)
- **Kolona:** `title`, `location`, `neighborhood`, `price`, `bedrooms`, `bathrooms`, `area_sqm`, `property_type`
- **Shpërndarja:** Prishtinë 9 prona; nga 5 prona për Gjilan, Pejë, Prizren, Ferizaj dhe Gjakovë

`neighborhood` është i plotësuar kryesisht për Prishtinë (p.sh. Qendra, Ulpiana, Dardani). Për qytetet e tjera mund të jetë bosh.

## Përgatitja

Të dhënat janë përgatitur manualisht për demonstrim ETL dhe analizë. Çmimet janë në **EUR** (vlera ilustrative). Nuk janë tërhequr nga portal real pa leje; për raportin akademik dokumentohet si **dataset sintetik i grupit**.

## Përdorimi në sistem

1. `etl_pipeline.py` lexon skedarin në nisjen e backend-it (nëse tabela `properties` është bosh).
2. Pas pastimit, llogaritet `price_per_sqm` dhe rreshtat ngarkohen në PostgreSQL.
3. Pronat e shtuara nga përdoruesit ruhen vetëm në DB (jo automatikisht në CSV).

Në demonstrimin e 21.12.2026 tabela `properties` kishte **34** rreshta pas ETL.

## Ringarkim nga CSV

```powershell
docker compose exec backend python etl_pipeline.py --force
docker compose exec backend python ml_model.py
docker compose restart backend
```
