from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import datetime, timezone
import re

class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    position: str
    education: str
    qualification: str
    additional_documents: str

class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    duration: str
    price_rub: int

class AppointmentCreate(BaseModel):
    patient_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=7, max_length=30)
    doctor_id: int | None = None
    service_id: int | None = None
    preferred_at: datetime
    comment: str = Field(default="", max_length=1500)
    consent: bool

    @field_validator("patient_name")
    @classmethod
    def clean_name(cls, value):
        value = " ".join(value.split())
        if not re.fullmatch(r"[А-Яа-яЁёA-Za-z\- ]{2,160}", value):
            raise ValueError("Укажите корректное имя")
        return value

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value):
        digits = re.sub(r"\D", "", value)
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Телефон должен содержать от 10 до 15 цифр")
        return value

    @field_validator("preferred_at")
    @classmethod
    def future_date(cls, value):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Дата записи должна быть в будущем")
        return value

class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_name: str
    phone: str
    doctor_id: int | None
    service_id: int | None
    preferred_at: datetime
    comment: str
    status: str
    created_at: datetime

class StatusUpdate(BaseModel):
    status: str = Field(pattern="^(new|confirmed|cancelled|completed)$")
