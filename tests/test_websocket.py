import pytest
import asyncio
import json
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


class TestWebSocket:
    def setup_method(self):
        """Setup test data"""
        db = TestingSessionLocal()
        
        # Create test user with unique email
        user = User(
            name="Test User",
            email="websocket.test@test.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.DOCTOR
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        self.user_id = user.id
        db.close()

    def teardown_method(self):
        """Clean up test data"""
        db = TestingSessionLocal()
        try:
            # Clean up test users
            db.query(User).filter(User.email.like("%websocket.test%")).delete()
            db.commit()
        finally:
            db.close()

    def test_websocket_connection_establishment(self):
        """Test WebSocket connection can be established"""
        with client.websocket_connect(f"/api/v1/ws/status/{self.user_id}") as websocket:
            # Should receive initial status message
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "status_update"
            assert message["user_id"] == self.user_id
            assert message["status"] == "online"

    def test_websocket_status_update(self):
        """Test WebSocket status update functionality"""
        with client.websocket_connect(f"/api/v1/ws/status/{self.user_id}") as websocket:
            # Send status update
            status_message = {
                "type": "status_update",
                "status": "busy"
            }
            websocket.send_text(json.dumps(status_message))
            
            # Should receive the status update back
            data = websocket.receive_text()
            message = json.loads(data)
            
            assert message["type"] == "status_update"
            assert message["user_id"] == self.user_id
            assert message["status"] == "busy"

    def test_websocket_disconnect_handling(self):
        """Test WebSocket disconnect handling"""
        with client.websocket_connect(f"/api/v1/ws/status/{self.user_id}") as websocket:
            # Connection should be established
            data = websocket.receive_text()
            message = json.loads(data)
            assert message["status"] == "online"
            
            # Close connection
            websocket.close()
            
            # Connection should be properly closed
            assert websocket.closed

    def test_websocket_invalid_user_id(self):
        """Test WebSocket connection with invalid user ID"""
        # Try to connect with non-existent user ID
        with pytest.raises(Exception):
            with client.websocket_connect("/api/v1/ws/status/999") as websocket:
                pass

    def test_websocket_multiple_connections(self):
        """Test multiple WebSocket connections"""
        # Create another user
        db = TestingSessionLocal()
        user2 = User(
            name="Test User 2",
            email="websocket.test2@test.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.PATIENT
        )
        db.add(user2)
        db.commit()
        db.refresh(user2)
        user2_id = user2.id
        db.close()
        
        # Connect both users
        with client.websocket_connect(f"/api/v1/ws/status/{self.user_id}") as ws1:
            with client.websocket_connect(f"/api/v1/ws/status/{user2_id}") as ws2:
                # Both should receive initial status
                data1 = ws1.receive_text()
                data2 = ws2.receive_text()
                
                message1 = json.loads(data1)
                message2 = json.loads(data2)
                
                assert message1["user_id"] == self.user_id
                assert message2["user_id"] == user2_id
                assert message1["status"] == "online"
                assert message2["status"] == "online" 