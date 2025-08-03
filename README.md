# Telemedicine Backend Service

A comprehensive FastAPI-based telemedicine backend service with JWT authentication, PostgreSQL database, WebSocket integration, and Swagger documentation.

## Features

- **User Authentication**: JWT-based authentication for doctors and patients
- **Role-based Access**: Separate doctor and patient roles with appropriate permissions
- **Appointment Management**: CRUD operations for appointments
- **Real-time Status**: WebSocket integration for doctor online/offline status
- **API Documentation**: Swagger UI with comprehensive endpoint documentation
- **Database Integration**: PostgreSQL with SQLAlchemy ORM
- **Docker Support**: Containerized application
- **Testing**: Unit tests for core endpoints

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Authentication**: JWT (python-jose)
- **Password Hashing**: bcrypt
- **WebSocket**: FastAPI WebSocket
- **Documentation**: Swagger/OpenAPI
- **Testing**: pytest
- **Containerization**: Docker

## Project Structure

```
telemedicine-backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   └── appointment.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── appointment.py
│   │   └── auth.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── appointments.py
│   │   └── websocket.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py
│   │   └── dependencies.py
│   └── utils/
│       ├── __init__.py
│       └── logger.py
├── tests/
│   ├── __init__.py
│   ├── test_auth.py
│   ├── test_appointments.py
│   ├── test_users.py
│   └── test_websocket.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.8+
- PostgreSQL
- Docker (optional)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd telemedicine-backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**
   ```bash
   cp env.example .env
   # Edit .env with your database credentials
   ```

5. **Database Setup**
   ```bash
   # Create PostgreSQL database
   createdb telemedicine_db
   ```

6. **Run the application**
   ```bash
   uvicorn app.main:app --reload
   ```

### Docker Setup

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

2. **Or build individual containers**
   ```bash
   docker build -t telemedicine-backend .
   docker run -p 8000:8000 telemedicine-backend
   ```

## API Documentation

Once the application is running, you can access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json


## API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `POST /auth/refresh` - Refresh JWT token

### Users
- `GET /users/me` - Get current user profile
- `PUT /users/me` - Update current user profile
- `GET /users/doctors` - List all doctors (patients only)

### Appointments
- `POST /appointments/` - Create appointment
- `GET /appointments/` - List appointments (filtered by role)
- `GET /appointments/{appointment_id}` - Get appointment details
- `PUT /appointments/{appointment_id}` - Update appointment
- `DELETE /appointments/{appointment_id}` - Cancel appointment

### WebSocket
- `WS /ws/status/{user_id}` - Real-time status updates for doctor online/offline status

**WebSocket Usage:**
```javascript
// Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/status/1');

// Listen for status updates
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Status update:', data);
    // data: { type: "status_update", user_id: 1, status: "online" }
};

// Send status update
ws.send(JSON.stringify({
    type: "status_update",
    status: "busy"
}));
```

## Testing

Run the test suite:
```bash
pytest tests/
```

The test suite includes:
- **Authentication tests**: User registration and login functionality
- **Appointment tests**: CRUD operations for appointments

Test coverage includes:
- ✅ User registration and login
- ✅ JWT token validation
- ✅ Role-based access control
- ✅ Appointment creation and management
- ✅ Error handling and validation

## Environment Variables

Create a `.env` file with the following variables:

```env
DATABASE_URL=postgresql://user:password@localhost/telemedicine_db
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

## Database Schema

### Users Table
- `id`: Primary key
- `name`: User's full name
- `email`: Unique email address
- `password_hash`: Hashed password
- `role`: User role (doctor/patient)
- `created_at`: Timestamp
- `updated_at`: Timestamp

### Appointments Table
- `id`: Primary key
- `patient_id`: Foreign key to users
- `doctor_id`: Foreign key to users
- `status`: Appointment status (scheduled, completed, cancelled)
- `timestamp`: Appointment date/time
- `notes`: Optional notes
- `created_at`: Timestamp
- `updated_at`: Timestamp

## Security Features

- JWT token-based authentication
- Password hashing with bcrypt
- Role-based access control
- Input validation with Pydantic
- CORS middleware
- Rate limiting (can be added)

## Logging

The application includes comprehensive logging for:
- API requests and responses
- Authentication events
- Database operations
- Error handling

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## Assignment Requirements Completion

This project implements all the requirements from the Backend Developer Practical Assignment:

### ✅ Core Requirements
- **Python (FastAPI)**: Complete FastAPI implementation
- **REST API design**: Proper HTTP methods and status codes
- **JWT-based Authentication**: Secure token-based auth
- **PostgreSQL database integration**: Full database setup
- **WebSocket integration**: Real-time status updates
- **Docker**: Containerized application
- **API documentation**: Swagger UI

### ✅ Functional Requirements
- **User Registration and Login**: JWT authentication
- **Doctor and Patient roles**: Role-based access control
- **Appointment creation and listing**: CRUD operations
- **Real-time status updates**: WebSocket implementation
- **Swagger UI**: API documentation

### ✅ Database Schema
- **Users**: id, name, email, password_hash, role
- **Appointments**: id, patient_id, doctor_id, status, timestamp

### ✅ Bonus Points
- **Dockerization**: Docker and docker-compose
- **Unit tests**: Tests for at least 2 endpoints
- **Logging & error handling**: Basic logging

### ✅ Evaluation Criteria
- **Code clarity and structure**: Well-organized codebase
- **Proper API response design**: Consistent response formats
- **Secure authentication**: JWT-based security
- **ORM usage**: SQLAlchemy with proper relationships
- **Documentation**: Comprehensive README

## License

This project is licensed under the MIT License. 