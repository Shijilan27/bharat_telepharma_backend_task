from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate, AppointmentResponse, AppointmentList
from app.core.dependencies import get_current_user, get_current_patient, get_current_doctor
from app.utils.logger import log_request, log_error

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("/", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment_data: AppointmentCreate,
    current_user: User = Depends(get_current_patient),
    db: Session = Depends(get_db)
):
    """Create a new appointment (patients only)"""
    try:
        # Verify doctor exists and is actually a doctor
        doctor = db.query(User).filter(
            User.id == appointment_data.doctor_id,
            User.role == UserRole.DOCTOR
        ).first()
        
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not found"
            )
        
        # Create appointment
        db_appointment = Appointment(
            patient_id=current_user.id,
            doctor_id=appointment_data.doctor_id,
            timestamp=appointment_data.timestamp,
            notes=appointment_data.notes
        )
        
        db.add(db_appointment)
        db.commit()
        db.refresh(db_appointment)
        
        log_request("POST", "/appointments/", status.HTTP_201_CREATED, current_user.id)
        return db_appointment
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "create appointment")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/", response_model=List[AppointmentList])
async def get_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get appointments based on user role"""
    try:
        if current_user.role == UserRole.PATIENT:
            # Patients see their own appointments
            appointments = db.query(Appointment).filter(
                Appointment.patient_id == current_user.id
            ).all()
        else:
            # Doctors see appointments where they are the doctor
            appointments = db.query(Appointment).filter(
                Appointment.doctor_id == current_user.id
            ).all()
        
        log_request("GET", "/appointments/", status.HTTP_200_OK, current_user.id)
        return appointments
        
    except Exception as e:
        log_error(e, "get appointments")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific appointment details"""
    try:
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )
        
        # Check if user has access to this appointment
        if current_user.role == UserRole.PATIENT:
            if appointment.patient_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
        else:
            if appointment.doctor_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
        
        log_request("GET", f"/appointments/{appointment_id}", status.HTTP_200_OK, current_user.id)
        return appointment
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "get appointment")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: int,
    appointment_update: AppointmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update appointment (doctors can update status, patients can update notes)"""
    try:
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )
        
        # Check if user has access to this appointment
        if current_user.role == UserRole.PATIENT:
            if appointment.patient_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
            # Patients can only update notes
            if appointment_update.notes is not None:
                appointment.notes = appointment_update.notes
        else:
            if appointment.doctor_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
            # Doctors can update status and notes
            if appointment_update.status is not None:
                appointment.status = appointment_update.status
            if appointment_update.notes is not None:
                appointment.notes = appointment_update.notes
            if appointment_update.timestamp is not None:
                appointment.timestamp = appointment_update.timestamp
        
        db.commit()
        db.refresh(appointment)
        
        log_request("PUT", f"/appointments/{appointment_id}", status.HTTP_200_OK, current_user.id)
        return appointment
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "update appointment")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel appointment (patients can cancel their appointments)"""
    try:
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment not found"
            )
        
        # Only patients can cancel appointments
        if current_user.role != UserRole.PATIENT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only patients can cancel appointments"
            )
        
        if appointment.patient_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Update status to cancelled instead of deleting
        appointment.status = AppointmentStatus.CANCELLED
        db.commit()
        
        log_request("DELETE", f"/appointments/{appointment_id}", status.HTTP_204_NO_CONTENT, current_user.id)
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "cancel appointment")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        ) 