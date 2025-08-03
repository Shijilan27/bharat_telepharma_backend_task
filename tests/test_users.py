import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import get_db, Base
from app.models.user import User, UserRole
from app.core.security import get_password_hash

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


class TestUsers:
    def setup_method(self):
        """Setup test data"""
        db = TestingSessionLocal()
        
        # Create test users
        patient = User(
            name="Test Patient",
            email="users.patient@test.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.PATIENT
        )
        
        doctor = User(
            name="Test Doctor",
            email="users.doctor@test.com",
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
            # Clean up test users
            db.query(User).filter(User.email.like("%users.%")).delete()
            db.commit()
        finally:
            db.close()

    def test_get_current_user_profile_success(self):
        """Test successful profile retrieval"""
        # Login as patient
        login_data = {
            "username": "users.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Get profile
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/users/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Patient"
        assert data["email"] == "users.patient@test.com"
        assert data["role"] == "patient"

    def test_get_current_user_profile_unauthorized(self):
        """Test profile retrieval without token"""
        response = client.get("/api/v1/users/me")
        assert response.status_code == 401

    def test_update_current_user_profile_success(self):
        """Test successful profile update"""
        # Login as patient
        login_data = {
            "username": "users.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Update profile
        update_data = {
            "name": "Updated Patient Name",
            "email": "updated.patient@test.com"
        }
        headers = {"Authorization": f"Bearer {token}"}
        response = client.put("/api/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Patient Name"
        assert data["email"] == "updated.patient@test.com"

    def test_update_current_user_profile_duplicate_email(self):
        """Test profile update with duplicate email"""
        # Login as patient
        login_data = {
            "username": "users.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Try to update with doctor's email
        update_data = {
            "email": "users.doctor@test.com"
        }
        headers = {"Authorization": f"Bearer {token}"}
        response = client.put("/api/v1/users/me", json=update_data, headers=headers)
        
        assert response.status_code == 400
        assert "Email already registered" in response.json()["detail"]

    def test_get_doctors_list_success(self):
        """Test successful doctors list retrieval"""
        # Login as patient
        login_data = {
            "username": "users.patient@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Get doctors list
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/users/doctors", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(doctor["role"] == "doctor" for doctor in data)

    def test_get_doctors_list_unauthorized(self):
        """Test doctors list retrieval without authentication"""
        response = client.get("/api/v1/users/doctors")
        assert response.status_code == 401

    def test_get_doctors_list_doctor_access_denied(self):
        """Test doctors list retrieval by doctor (should be denied)"""
        # Login as doctor
        login_data = {
            "username": "users.doctor@test.com",
            "password": "password123"
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # Try to get doctors list as doctor
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/users/doctors", headers=headers)
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"] 