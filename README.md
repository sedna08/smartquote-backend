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
- **Email**: FastAPI-Mail
- **Rate Limiting**: SlowAPI
- **Logging**: Python logging with rotation
- **Testing**: Pytest with coverage
- **Code Quality**: Black, Flake8, isort, mypy
- **Security**: Bandit, pre-commit hooks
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

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Run setup script (creates .env, installs pre-commit hooks)
python setup.py
```

### 2. Configure Environment

The setup script creates a `.env` file. Update these important settings:

```env
# Generate secure key with: python -c "import secrets; print(secrets.token_urlsafe(32))"
SECRET_KEY=your-generated-secret-key

# Email settings (required for email verification)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

**Email Setup (Gmail):**
1. Enable 2-Factor Authentication
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Use the 16-character password in `MAIL_PASSWORD`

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
make migration-create

# Apply migrations
make migration-upgrade
```

### 5. Run Tests

```bash
# Run all tests
make test

# Run with coverage
make test-cov
```

### 6. Start Application

```bash
make run

# Application will be available at:
# - API: http://localhost:8000
# - Docs: http://localhost:8000/api/docs
# - ReDoc: http://localhost:8000/api/redoc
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

# Development
make run                # Run development server
make format             # Format code (Black + isort)
make lint               # Run linters (Flake8 + mypy)
make security           # Run security checks (Bandit)

# Testing
make test               # Run all tests
make test-cov           # Run tests with coverage
make test-watch         # Run tests in watch mode

# Cleanup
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

#### Register User (Rate Limited: 5/minute)
```bash
POST /api/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

# Response: User object + verification email sent
```

#### Verify Email
```bash
POST /api/auth/verify-email
Content-Type: application/json

{
  "token": "verification-token-from-email"
}

# Response: Email verified + welcome email sent
```

#### Resend Verification Email (Rate Limited: 3/hour)
```bash
POST /api/auth/resend-verification
Content-Type: application/json

{
  "email": "user@example.com"
}
```

#### Login (Rate Limited: 10/minute)
```bash
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=SecurePass123!

# Note: Email must be verified to login
```

#### Password Reset Request (Rate Limited: 3/hour)
```bash
POST /api/auth/password-reset-request
Content-Type: application/json

{
  "email": "user@example.com"
}

# Response: Password reset email sent (if email exists)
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
- ✅ Email verification for new accounts
- ✅ Rate limiting on authentication endpoints
- ✅ Current password verification for changes
- ✅ Email uniqueness validation
- ✅ Account soft deletion (deactivation)
- ✅ Request ID tracking
- ✅ Comprehensive audit logging
- ✅ CORS configuration
- ✅ SQL injection protection via SQLAlchemy ORM
- ✅ Pre-commit security scanning with Bandit
- ✅ Secret detection in code

## Database Schema

### Users Table
```python
class User(Base):
    __tablename__ = "users"

    id: int                    # Primary key
    email: str                 # Unique, indexed
    hashed_password: str       # bcrypt hashed
    is_active: bool           # Soft delete flag
    is_verified: bool         # Email verification status
    verification_token: str   # Email verification token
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
make test

# Run with coverage report
make test-cov

# Run specific test file
pytest tests/test_auth.py -v

# Run in watch mode (runs tests on file changes)
make test-watch
```

### Test Coverage
- ✅ Unit tests for security functions
- ✅ Integration tests for all API endpoints
- ✅ Authentication flow tests
- ✅ Email verification tests
- ✅ Password reset tests
- ✅ Rate limiting tests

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

- [x] Add email verification for registration
- [x] Add rate limiting
- [x] Set up automated testing (pytest)
- [x] Add pre-commit hooks
- [x] Add security scanning (Bandit)
- [ ] Implement refresh tokens
- [ ] Add business profile models
- [ ] Add quote management system
- [ ] Implement PDF generation
- [ ] Set up CI/CD pipeline
- [ ] Add API documentation examples
- [ ] Implement WebSocket support for real-time updates

## Additional Documentation

- [DEVELOPMENT.md](DEVELOPMENT.md) - Detailed development guide
- [API Documentation](http://localhost:8000/api/docs) - Interactive API docs (when running)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `make test`
5. Run security checks: `make security`
6. Format code: `make format`
7. Commit changes (pre-commit hooks will run automatically)
8. Push to your fork
9. Create a Pull Request

## License

MIT License - See LICENSE file for details
