from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from admin_config import ensure_admin_account, role_for_registration
from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from database import Base, Property, SessionLocal, User, engine, get_db, wait_for_db
from migrations import apply_migrations
from property_permissions import require_property_modify
from etl_pipeline import run_etl
from neighborhoods import list_cities, list_neighborhoods
from ml_model import predict_price, train_model
from schemas import (
    LoginRequest,
    PredictRequest,
    PredictResponse,
    PropertyCreate,
    PropertyList,
    PropertyOut,
    PropertyUpdate,
    Token,
    UserCreate,
    UserOut,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    wait_for_db()
    Base.metadata.create_all(bind=engine)
    apply_migrations()
    etl_report = run_etl()
    print(f"ETL: {etl_report}")
    try:
        model_report = train_model()
        print(f"Modeli u trajnua: {model_report}")
    except Exception as exc:
        print(f"Trajnimi i modelit dështoi: {exc}")
    db = SessionLocal()
    try:
        ensure_admin_account(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Real Estate Data Engine",
    description=(
        "Platformë për analizën, procesimin e të dhënave dhe "
        "parashikimin e çmimeve të pasurive të paluajtshme."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Real Estate Data Engine API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email-i ekziston tashmë")
    try:
        hashed = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    role = role_for_registration(payload.email, payload.role)
    user = User(email=payload.email, hashed_password=hashed, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@app.post("/api/auth/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ose fjalëkalim i gabuar",
        )
    return Token(access_token=create_access_token(user.email, user.role))


@app.get("/api/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


def _get_property_or_404(property_id: int, db: Session) -> Property:
    prop = db.query(Property).filter(Property.id == property_id).first()
    if prop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prona nuk u gjet")
    return prop


def _apply_property_fields(prop: Property, payload: PropertyCreate | PropertyUpdate) -> None:
    prop.title = payload.title
    prop.location = payload.location
    prop.neighborhood = payload.neighborhood
    prop.price = payload.price
    prop.bedrooms = payload.bedrooms
    prop.bathrooms = payload.bathrooms
    prop.area_sqm = payload.area_sqm
    prop.property_type = payload.property_type
    prop.price_per_sqm = round(float(payload.price) / float(payload.area_sqm), 2)


@app.get("/api/locations/cities")
def get_cities():
    return {"cities": list_cities()}


@app.get("/api/locations/neighborhoods")
def get_neighborhoods(location: str = Query(min_length=1)):
    return {"location": location.strip(), "neighborhoods": list_neighborhoods(location)}


@app.get("/api/properties", response_model=PropertyList)
def list_properties(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=500),
    location: str | None = Query(default=None),
    neighborhood: str | None = Query(default=None),
    min_price: float | None = Query(default=None, gt=0),
    max_price: float | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    query = db.query(Property)
    if location:
        query = query.filter(Property.location.ilike(f"%{location.strip()}%"))
    if neighborhood:
        query = query.filter(Property.neighborhood.ilike(f"%{neighborhood.strip()}%"))
    if min_price is not None:
        query = query.filter(Property.price >= min_price)
    if max_price is not None:
        query = query.filter(Property.price <= max_price)

    total = query.count()
    rows = (
        query.order_by(Property.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PropertyList(
        total=total,
        page=page,
        page_size=page_size,
        items=[PropertyOut.model_validate(row) for row in rows],
    )


@app.get("/api/properties/{property_id}", response_model=PropertyOut)
def get_property(property_id: int, db: Session = Depends(get_db)):
    return PropertyOut.model_validate(_get_property_or_404(property_id, db))


@app.post("/api/properties", response_model=PropertyOut, status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prop = Property(
        title=payload.title,
        location=payload.location,
        price=payload.price,
        bedrooms=payload.bedrooms,
        bathrooms=payload.bathrooms,
        area_sqm=payload.area_sqm,
        price_per_sqm=round(payload.price / payload.area_sqm, 2),
        property_type=payload.property_type,
        neighborhood=payload.neighborhood,
        created_by_id=current_user.id,
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return PropertyOut.model_validate(prop)


@app.put("/api/properties/{property_id}", response_model=PropertyOut)
def update_property(
    property_id: int,
    payload: PropertyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prop = _get_property_or_404(property_id, db)
    require_property_modify(current_user, prop)
    _apply_property_fields(prop, payload)
    db.commit()
    db.refresh(prop)
    return PropertyOut.model_validate(prop)


@app.delete("/api/properties/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_property(
    property_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    prop = _get_property_or_404(property_id, db)
    db.delete(prop)
    db.commit()
    return None


@app.post("/api/predict", response_model=PredictResponse)
def predict(payload: PredictRequest):
    try:
        predicted = predict_price(
            location=payload.location,
            neighborhood=payload.neighborhood,
            bedrooms=payload.bedrooms,
            bathrooms=payload.bathrooms,
            area_sqm=payload.area_sqm,
            property_type=payload.property_type,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Modeli nuk është gati: {exc}",
        ) from exc
    return PredictResponse(predicted_price=predicted)
