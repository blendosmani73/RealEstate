# Specifikimi i kërkesave — Real Estate Data Engine

**Lënda:** Sistemet e procesimit të të dhënave Dizajnuese  
**Mësimdhënës:** Prof. Dr. Sc. Liridon Hoti

## 1. Problemi dhe konteksti

Pasuritë e paluajtshme gjenerojnë të dhëna të shpërndara (çmim, lokacion, sipërfaqe, tipologji). Pa përpunim, vlerësimi i tregut dhe parashikimi i çmimeve është i vështirë. Sistemi synon të **marrë** të dhëna nga CSV, t’i **pastron** dhe t’i **ruajë** në PostgreSQL, t’i **shërbejë** përmes API REST, t’i **analizojë** në dashboard dhe të **parashikojë** çmime me model ML.

**Objektivat:**

- Automatizim ETL nga burimi deri te databaza.
- Qasje e strukturuar (API + UI) me validim dhe siguri.
- Analizë vizuale dhe parashikim për mbështetje vendimi.

## 2. Aktoret dhe rolet

| Aktori | Përshkrim | Rolet |
|--------|-----------|--------|
| Vizitor | Shikon dashboard, liston prona, përdor parashikimin ML | — |
| Përdorues i regjistruar (`user`) | Shton prona; **përditëson vetëm pronat e veta** | JWT |
| Administrator (`admin`) | Përditëson/fshin **çdo** pronë (edhe nga ETL) | JWT + rol |

## 3. Kërkesat funksionale (testueshme)

| ID | Kërkesa | Verifikimi |
|----|---------|------------|
| RF1 | Sistemi ngarkon `data.csv`, pastron dhe fut rreshtat në `properties` | Log ETL në nisjen e backend; numri i rreshtave në DB |
| RF2 | Përdoruesi liston prona me faqëzim dhe filtra (`location`, `neighborhood`, `min_price`, `max_price`) | `GET /api/properties`, seksioni Pronat |
| RF3 | Përdoruesi i autentifikuar shton pronë; serveri llogarit `price_per_sqm` | `POST /api/properties` + JWT |
| RF4 | Përdoruesi i autentifikuar përditëson pronë ekzistuese | `PUT /api/properties/{id}` |
| RF5 | Administratori fshin pronë | `DELETE /api/properties/{id}`, rol `admin` |
| RF6 | Sistemi parashikon çmim nga tiparet e pronës | `POST /api/predict` |
| RF7 | Dashboard shfaq statistika dhe grafikë (mesatare sipas lokacionit, sipërfaqe vs çmim) | Streamlit seksioni 1 |
| RF8 | Regjistrim dhe login me token JWT | `POST /api/auth/register`, `/login`, `/me` |

## 4. Kërkesat jofunksionale

| ID | Kërkesa | Zbatim |
|----|---------|--------|
| RNF1 Siguri | Validim server-side, bcrypt, JWT, sekrete në `.env` | `schemas.py`, `auth.py` |
| RNF2 Integritet | CHECK `price > 0`, `area_sqm > 0`, email UNIQUE | `schema.sql` |
| RNF3 Performancë | Indekse B-Tree për filtra të shpeshta | `location`, `price`, `property_type` |
| RNF4 Besueshmëri | Pritje DB, health check, trajtim gabimesh HTTP | `wait_for_db`, `/health` |
| RNF5 Mirëmbajtje | Module të ndara (ETL, ML, API, UI), Docker | struktura projektit |
| RNF6 Riprodhueshmëri | `docker compose up --build`, `requirements.txt` | README |

## 5. Burimi i të dhënave

Shiko `docs/DATA_SOURCE.md`.

## 6. Kufizime të njohura

- Dataset i vogël (34 rreshta fillestare) — modeli ML është demonstrues (R² ≈ 0.42 në test set).
- Pa cache / load balancer — shkallëzim horizontal nuk është implementuar.
- `created_by_id` lidh pronën me përdoruesin që e krijoi; pronat e ETL kanë `created_by_id` NULL dhe ndryshohen vetëm nga admin.
