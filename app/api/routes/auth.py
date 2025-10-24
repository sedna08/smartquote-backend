from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.core.database import get_db
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    verify_token
)
from app.core.config import settings
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserResponse,
    Token,
    PasswordResetRequest,
    PasswordReset
)
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user."""
    logger.info(f"Registration attempt for email: {user.email}")
    
    try:
        # Check if user exists
        db_user = db.query(User).filter(User.email == user.email).first()
        if db_user:
            logger.warning(f"Registration failed: Email already exists - {user.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        hashed_password = get_password_hash(user.password)
        new_user = User(email=user.email, hashed_password=hashed_password)
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"User registered successfully: {user.email} (ID: {new_user.id})")
        return new_user
        
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during registration for {user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during registration"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during registration for {user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Authenticate user and return access token."""
    logger.info(f"Login attempt for email: {form_data.username}")
    
    try:
        # Authenticate user
        user = db.query(User).filter(User.email == form_data.username).first()
        
        if not user:
            logger.warning(f"Login failed: User not found - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not verify_password(form_data.password, user.hashed_password):
            logger.warning(f"Login failed: Invalid password - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not user.is_active:
            logger.warning(f"Login failed: Inactive user - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive"
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )
        
        logger.info(f"Login successful: {form_data.username} (ID: {user.id})")
        return {"access_token": access_token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during login for {form_data.username}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during login"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during login for {form_data.username}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

@router.post("/password-reset-request")
async def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db)
):
    """Request a password reset token."""
    logger.info(f"Password reset requested for email: {request.email}")
    
    try:
        user = db.query(User).filter(User.email == request.email).first()
        if not user:
            # Don't reveal if email exists or not
            logger.info(f"Password reset requested for non-existent email: {request.email}")
            return {"message": "If the email exists, a reset link has been sent"}
        
        # Create reset token (valid for 1 hour)
        reset_token = create_access_token(
            data={"sub": user.email, "type": "reset"},
            expires_delta=timedelta(hours=1)
        )
        
        # TODO: Send email with reset link
        # For now, log token (in production, send via email)
        logger.info(f"Password reset token generated for {user.email}")
        logger.debug(f"Reset token: {reset_token}")  # Remove in production
        
        return {"message": "If the email exists, a reset link has been sent"}
        
    except SQLAlchemyError as e:
        logger.error(f"Database error during password reset request for {request.email}: {str(e)}")
        # Don't reveal the error to the user
        return {"message": "If the email exists, a reset link has been sent"}
    except Exception as e:
        logger.exception(f"Unexpected error during password reset request for {request.email}: {str(e)}")
        return {"message": "If the email exists, a reset link has been sent"}

@router.post("/password-reset")
async def reset_password(
    reset: PasswordReset,
    db: Session = Depends(get_db)
):
    """Reset user password using a valid reset token."""
    logger.info("Password reset attempt")
    
    try:
        email = verify_token(reset.token)
        if not email:
            logger.warning("Password reset failed: Invalid or expired token")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired token"
            )
        
        user = db.query(User).filter(User.email == email).first()
        if not user:
            logger.error(f"Password reset failed: User not found for email {email}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update password
        user.hashed_password = get_password_hash(reset.new_password)
        db.commit()
        
        logger.info(f"Password reset successful for user: {email} (ID: {user.id})")
        return {"message": "Password reset successful"}
        
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during password reset: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during password reset"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during password reset: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )