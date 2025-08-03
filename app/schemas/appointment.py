from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.appointment import AppointmentStatus


class AppointmentBase(BaseModel):
    doctor_id: int
    timestamp: datetime
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    status: Optional[AppointmentStatus] = None
    timestamp: Optional[datetime] = None
    notes: Optional[str] = None


class AppointmentResponse(AppointmentBase):
    id: int
    patient_id: int
    status: AppointmentStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AppointmentList(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    status: AppointmentStatus
    timestamp: datetime
    notes: Optional[str] = None

    class Config:
        from_attributes = True 