import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import get_db, Base
from app.models.user import User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.core.security import get_password_hash
from datetime import datetime, timedelta

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create test tables
Base.metadata.create_all(bind=engine)


def override_get_db():
    """Override database dependency for testing"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestAppointments:
    def setup_method(self):
        """Setup test data"""
        db = TestingSessionLocal()
        
        # Create test users
        patient = User(
            name="Test Patient",
            email="appointments.patient@test.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.PATIENT
        )
        
        doctor = User(
            name="Test Doctor",
            email="appointments.doctor@test.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.DOCTOR
        )
        
        db.add(patient)
        db.add(doctor)
        db.commit()
        db.refresh(patient)
        db.refresh(doctor)
        
        self.patient_id = patient.id
        self.doctor_id = doctor.id
        db.close()

    def teardown_method(self):
        """Clean up test data"""
        db = TestingSessionLocal()
        try:
            # Clean up test users and appointments
            db.query(User).filter(User.email.like("%appointments.%")).delete()
            db.commit()
        finally:
            db.close()

    def test_create_appointment_success(self):
        """Test successful appointment creation"""
        # Login as patient
        login_data = {
            "username": "appointments.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create appointment
        appointment_data = {
            "doctor_id": self.doctor_id,
            "timestamp": (datetime.now() + timedelta(days=1)).isoformat(),
            "notes": "Test appointment"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/v1/appointments/", json=appointment_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["patient_id"] == self.patient_id
        assert data["doctor_id"] == self.doctor_id
        assert data["status"] == "scheduled"

    def test_create_appointment_invalid_doctor(self):
        """Test appointment creation with invalid doctor"""
        # Login as patient
        login_data = {
            "username": "appointments.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Try to create appointment with non-existent doctor
        appointment_data = {
            "doctor_id": 999,
            "timestamp": (datetime.now() + timedelta(days=1)).isoformat(),
            "notes": "Test appointment"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/v1/appointments/", json=appointment_data, headers=headers)
        
        assert response.status_code == 404
        assert "Doctor not found" in response.json()["detail"]

    def test_get_appointments_patient(self):
        """Test getting appointments for patient"""
        # Login as patient
        login_data = {
            "username": "appointments.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create an appointment first
        appointment_data = {
            "doctor_id": self.doctor_id,
            "timestamp": (datetime.now() + timedelta(days=1)).isoformat(),
            "notes": "Test appointment"
        }
        
        headers = {"Authorization": f"Bearer {token}"}
        client.post("/api/v1/appointments/", json=appointment_data, headers=headers)
        
        # Get appointments
        response = client.get("/api/v1/appointments/", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert data[0]["patient_id"] == self.patient_id

    def test_get_appointments_doctor(self):
        """Test getting appointments for doctor"""
        # Login as doctor
        login_data = {
            "username": "appointments.doctor@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Create an appointment first (as patient)
        patient_login_data = {
            "username": "appointments.patient@test.com",
            "password": "password123"
        }
        patient_login_response = client.post("/api/v1/auth/login", data=patient_login_data)
        patient_token = patient_login_response.json()["access_token"]
        
        appointment_data = {
            "doctor_id": self.doctor_id,
            "timestamp": (datetime.now() + timedelta(days=1)).isoformat(),
            "notes": "Test appointment"
        }
        
        patient_headers = {"Authorization": f"Bearer {patient_token}"}
        client.post("/api/v1/appointments/", json=appointment_data, headers=patient_headers)
        
        # Get appointments as doctor
        doctor_headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/appointments/", headers=doctor_headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert data[0]["doctor_id"] == self.doctor_id 