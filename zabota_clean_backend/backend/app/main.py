import json
import os
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import select

from .database import Base, engine, get_db
from .models import Doctor, Service, Appointment, AdminUser
from .schemas import DoctorOut, ServiceOut, AppointmentCreate, AppointmentOut, StatusUpdate
from .security import verify_password, create_access_token, hash_password, get_current_admin

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"
app = FastAPI(title="Забота — API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def initialize():
    Base.metadata.create_all(bind=engine)
    from .database import SessionLocal
    db = SessionLocal()
    try:
        seed_path = Path(__file__).with_name("seed.json")
        seed = json.loads(seed_path.read_text(encoding="utf-8"))
        if db.query(Doctor).count() == 0:
            db.add_all([Doctor(**item) for item in seed["doctors"]])
        if db.query(Service).count() == 0:
            db.add_all([Service(**item) for item in seed["services"]])

        username = os.getenv("ADMIN_USERNAME", "admin").strip()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not username or not password:
            raise RuntimeError("Set ADMIN_USERNAME and ADMIN_PASSWORD before starting the API")
        admin = db.query(AdminUser).filter_by(username=username).first()
        if admin is None:
            db.add(AdminUser(username=username, password_hash=hash_password(password), is_active=True))
        else:
            # Deliberately synchronize the configured admin password on each startup.
            admin.password_hash = hash_password(password)
            admin.is_active = True
        db.commit()
    finally:
        db.close()

@app.on_event("startup")
def startup():
    initialize()

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "zabota-api"}

@app.get("/api/specialists", response_model=list[DoctorOut])
def specialists(db: Session = Depends(get_db)):
    return db.scalars(select(Doctor).where(Doctor.active == True).order_by(Doctor.id)).all()

@app.get("/api/services", response_model=list[ServiceOut])
def services(q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Service).where(Service.active == True).order_by(Service.code)
    if q:
        if len(q) > 100:
            raise HTTPException(422, "Слишком длинный поисковый запрос")
        stmt = stmt.where(Service.name.ilike(f"%{q}%"))
    return db.scalars(stmt).all()

@app.post("/api/appointments", response_model=AppointmentOut, status_code=201)
def create_appointment(data: AppointmentCreate, db: Session = Depends(get_db)):
    if not data.consent:
        raise HTTPException(status_code=422, detail="Необходимо согласие на обработку персональных данных")
    if data.doctor_id and not db.get(Doctor, data.doctor_id):
        raise HTTPException(status_code=404, detail="Специалист не найден")
    if data.service_id and not db.get(Service, data.service_id):
        raise HTTPException(status_code=404, detail="Услуга не найдена")
    item = Appointment(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.post("/api/auth/token")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(AdminUser).filter_by(username=form.username, is_active=True).first()
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token(user.username), "token_type": "bearer"}

@app.get("/api/admin/appointments", response_model=list[AppointmentOut])
def admin_appointments(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    return db.scalars(select(Appointment).order_by(Appointment.created_at.desc())).all()

@app.patch("/api/admin/appointments/{appointment_id}", response_model=AppointmentOut)
def update_appointment(appointment_id: int, data: StatusUpdate, db: Session = Depends(get_db),
                       admin=Depends(get_current_admin)):
    item = db.get(Appointment, appointment_id)
    if not item:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    item.status = data.status
    db.commit()
    db.refresh(item)
    return item

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")

@app.get("/{page}.html", include_in_schema=False)
def html_page(page: str):
    target = FRONTEND_DIR / f"{page}.html"
    if not target.is_file():
        raise HTTPException(404, "Страница не найдена")
    return FileResponse(target)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
