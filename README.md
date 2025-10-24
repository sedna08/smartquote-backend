# SmartQuote Backend

FastAPI backend for SmartQuote - Professional Quote Management System

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy 2.0
- **Validation**: Pydantic v2
- **Authentication**: JWT (PyJWT)
- **Password Hashing**: bcrypt
- **Migrations**: Alembic
- **Logging**: Python logging with rotation
- **Development**: Docker Compose

## Prerequisites

- Python 3.10+
- Docker Desktop (for PostgreSQL)
- Make (optional, for easier commands)

## Quick Start

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd smartquote-backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

### 2. Environment Configuration

Create `.env` file:

```bash
# Application Settings
APP_NAME=SmartQuote API
ENVIRONMENT=development
DEBUG=True

# Database Settings (Docker PostgreSQL)
DATABASE_URL=postgresql://smartquote_user:smartquote_password@localhost:5432/smartquote_db

# Security Settings
SECRET_KEY=your-super-secret-key-change-in-production-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS Settings
FRONTEND_URL=http://localhost:3000

# Logging Settings
LOG_LEVEL=INFO
```

Generate a secure SECRET_KEY:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Start Database

```bash
# Using Make (recommended)
make db-up

# Or using Docker Compose
docker-compose up -d postgres
```

### 4. Run Migrations

```bash
# Create initial migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head

# Or using Make
make migration-create
make migration-upgrade
```

### 5. Start Application

```bash
# Using Make
make run

# Or directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Development Tools

### Database Access

**PostgreSQL Direct:**
- Host: `localhost:5432`
- User: `smartquote_user`
- Password: `smartquote_password`
- Database: `smartquote_db`

**PgAdmin Web Interface:**
- URL: `http://localhost:5050`
- Email: `admin@smartquote.com`
- Password: `admin123`

### API Documentation

- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`

### Useful Commands

```bash
# Database
make db-up              # Start PostgreSQL
make db-down            # Stop PostgreSQL
make db-shell           # Open psql shell
make db-logs            # View database logs
make pgadmin            # Open PgAdmin

# Migrations
make migration-create   # Create new migration
make migration-upgrade  # Apply migrations
make migration-downgrade # Rollback last migration

# Application
make run                # Run development server
make test               # Run tests
make clean              # Remove containers and volumes
```

## Project Structure

```
smartquote-backend/
├── alembic/                    # Database migrations
│   ├── versions/              # Migration files
│   └── env.py                 # Alembic configuration
├── app/
│   ├── api/
│   │   ├── dependencies.py    # Auth dependencies
│   │   └── routes/
│   │       ├── auth.py        # Authentication endpoints
│   │       └── users.py       # User management endpoints
│   ├── core/
│   │   ├── config.py          # Application settings
│   │   ├── database.py        # Database connection
│   │   ├── security.py        # JWT & password utilities
│   │   └── logging_config.py  # Logging configuration
│   ├── models/
│   │   └── user.py            # SQLAlchemy ORM models
│   ├── schemas/
│   │   └── user.py            # Pydantic validation schemas
│   └── main.py                # FastAPI application
├── logs/                       # Application logs (auto-created)
├── docker-compose.yml          # Docker services configuration
├── alembic.ini                # Alembic settings
├── .env                       # Environment variables
├── .gitignore
├── Makefile                   # Development commands
├── README.md
└── requirements.txt
```

## Logging

All application events are logged to:
- **Console**: INFO level and above
- **app.log**: All logs with rotation (10MB, 5 backups)
- **error.log**: ERROR level and above

Logs include:
- Request/Response tracking with unique request IDs
- Authentication events
- Database operations
- Error traces

## API Endpoints

### Authentication

**Register User**
```bash
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Login**
```bash
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=SecurePass123!
```

**Password Reset Request**
```bash
POST /api/auth/password-reset-request
Content-Type: application/json

{
  "email": "user@example.com"
}
```

**Reset Password**
```bash
POST /api/auth/password-reset
Content-Type: application/json

{
  "token": "reset_token_here",
  "new_password": "NewSecurePass123!"
}
```

### User Management

**Get Profile**
```bash
GET /api/users/me
Authorization: Bearer {access_token}
```

**Update Profile**
```bash
PUT /api/users/me
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "email": "newemail@example.com",
  "password": "NewPassword123!",
  "current_password": "CurrentPassword123!"
}
```

**Delete Account**
```bash
DELETE /api/users/me
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "password": "CurrentPassword123!",
  "confirm": true
}
```

## Security Features

- ✅ JWT authentication with secure tokens
- ✅ Password hashing with bcrypt
- ✅ Password strength validation (uppercase, lowercase, digit, special char)
- ✅ Current password verification for changes
- ✅ Email uniqueness validation
- ✅ Account soft deletion (deactivation)
- ✅ Request ID tracking
- ✅ Comprehensive audit logging
- ✅ CORS configuration
- ✅ SQL injection protection via SQLAlchemy ORM

## Database Schema

### Users Table
```python
class User(Base):
    __tablename__ = "users"
    
    id: int                    # Primary key
    email: str                 # Unique, indexed
    hashed_password: str       # bcrypt hashed
    is_active: bool           # Soft delete flag
    created_at: datetime      # Auto-generated
    updated_at: datetime      # Auto-updated
```

## Deployment

### Render.com

1. **Create PostgreSQL Database**
   - New → PostgreSQL
   - Copy Internal Database URL

2. **Create Web Service**
   - New → Web Service
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

3. **Environment Variables**
   - `DATABASE_URL`: (from step 1)
   - `SECRET_KEY`: (generate with command above)
   - `ALGORITHM`: `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES`: `30`
   - `FRONTEND_URL`: (your frontend URL)

4. **Run Migrations**
   ```bash
   # On Render shell
   alembic upgrade head
   ```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py -v
```

## Troubleshooting

**Database connection failed?**
```bash
# Check if PostgreSQL is running
docker-compose ps

# View database logs
make db-logs
```

**Migrations not working?**
```bash
# Ensure all models are imported in alembic/env.py
# Delete and recreate migrations
alembic revision --autogenerate -m "Fresh start"
alembic upgrade head
```

**Port already in use?**
```bash
# Change port in docker-compose.yml or stop conflicting service
netstat -ano | findstr :5432  # Windows
lsof -i :5432  # Mac/Linux
```

## Next Steps

- [ ] Add email verification for registration
- [ ] Implement refresh tokens
- [ ] Add rate limiting
- [ ] Set up automated testing (pytest)
- [ ] Add business profile models
- [ ] Add quote management system
- [ ] Implement PDF generation
- [ ] Set up CI/CD pipeline

## License

MIT License - See LICENSE file for details