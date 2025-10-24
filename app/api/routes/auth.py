import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.email import send_password_reset_email, send_verification_email, send_welcome_email
from app.core.security import create_access_token, get_password_hash, verify_password, verify_token
from app.models.user import User
from app.schemas.user import (
    EmailVerification,
    PasswordReset,
    PasswordResetRequest,
    Token,
    UserCreate,
    UserResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(user: UserCreate, request: Request, db: Session = Depends(get_db)):
    """Register a new user."""
    logger.info(f"Registration attempt for email: {user.email}")

    try:
        # Check if user exists
        db_user = db.query(User).filter(User.email == user.email).first()
        if db_user:
            logger.warning(f"Registration failed: Email already exists - {user.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
            )

        # Create verification token
        verification_token = create_access_token(
            data={"sub": user.email, "type": "verification"},
            expires_delta=timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS),
        )

        # Create new user
        hashed_password = get_password_hash(user.password)
        new_user = User(
            email=user.email,
            hashed_password=hashed_password,
            verification_token=verification_token,
            is_verified=False,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        # Send verification email
        try:
            await send_verification_email(user.email, verification_token)
            logger.info(f"Verification email sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send verification email: {str(e)}")
            # Don't fail registration if email fails

        logger.info(f"User registered successfully: {user.email} (ID: {new_user.id})")
        return new_user

    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during registration for {user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during registration",
        )
    except Exception as e:
        logger.exception(f"Unexpected error during registration for {user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred"
        )


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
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
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

        if not user.is_verified:
            logger.warning(f"Login failed: Unverified user - {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Please check your email for verification link.",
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
            detail="An error occurred during login",
        )
    except Exception as e:
        logger.exception(f"Unexpected error during login for {form_data.username}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred"
        )


@router.post("/password-reset-request")
@limiter.limit("3/hour")
async def request_password_reset(
    request: Request, reset_request: PasswordResetRequest, db: Session = Depends(get_db)
):
    """Request a password reset token."""
    logger.info(f"Password reset requested for email: {reset_request.email}")

    try:
        user = db.query(User).filter(User.email == reset_request.email).first()
        if not user:
            # Don't reveal if email exists or not
            logger.info(f"Password reset requested for non-existent email: {reset_request.email}")
            return {"message": "If the email exists, a reset link has been sent"}

        # Create reset token (valid for 1 hour)
        reset_token = create_access_token(
            data={"sub": user.email, "type": "reset"}, expires_delta=timedelta(hours=1)
        )

        # Send password reset email
        try:
            await send_password_reset_email(user.email, reset_token)
            logger.info(f"Password reset email sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send password reset email: {str(e)}")
            # Don't reveal the error to the user

        return {"message": "If the email exists, a reset link has been sent"}

    except SQLAlchemyError as e:
        logger.error(
            f"Database error during password reset request for {reset_request.email}: {str(e)}"
        )
        # Don't reveal the error to the user
        return {"message": "If the email exists, a reset link has been sent"}
    except Exception as e:
        logger.exception(
            f"Unexpected error during password reset request for {reset_request.email}: {str(e)}"
        )
        return {"message": "If the email exists, a reset link has been sent"}


@router.post("/password-reset")
async def reset_password(reset: PasswordReset, db: Session = Depends(get_db)):
    """Reset user password using a valid reset token."""
    logger.info("Password reset attempt")

    try:
        email = verify_token(reset.token)
        if not email:
            logger.warning("Password reset failed: Invalid or expired token")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token"
            )

        user = db.query(User).filter(User.email == email).first()
        if not user:
            logger.error(f"Password reset failed: User not found for email {email}")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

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
            detail="An error occurred during password reset",
        )
    except Exception as e:
        logger.exception(f"Unexpected error during password reset: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred"
        )


@router.post("/verify-email")
async def verify_email(verification: EmailVerification, db: Session = Depends(get_db)):
    """Verify user email with token."""
    logger.info("Email verification attempt")

    try:
        email = verify_token(verification.token)
        if not email:
            logger.warning("Email verification failed: Invalid or expired token")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token",
            )

        user = db.query(User).filter(User.email == email).first()
        if not user:
            logger.error(f"Email verification failed: User not found for email {email}")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        if user.is_verified:
            logger.info(f"Email already verified for user: {email}")
            return {"message": "Email already verified"}

        # Mark email as verified
        user.is_verified = True
        user.verification_token = None
        db.commit()

        # Send welcome email
        try:
            await send_welcome_email(user.email)
            logger.info(f"Welcome email sent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send welcome email: {str(e)}")
            # Don't fail verification if welcome email fails

        logger.info(f"Email verified successfully for user: {email} (ID: {user.id})")
        return {"message": "Email verified successfully"}

    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during email verification: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during email verification",
        )
    except Exception as e:
        logger.exception(f"Unexpected error during email verification: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred"
        )


@router.post("/resend-verification")
@limiter.limit("3/hour")
async def resend_verification_email(
    request: Request,
    email_request: PasswordResetRequest,  # Reuse schema, only need email
    db: Session = Depends(get_db),
):
    """Resend verification email."""
    logger.info(f"Verification email resend requested for: {email_request.email}")

    try:
        user = db.query(User).filter(User.email == email_request.email).first()

        if not user:
            # Don't reveal if email exists
            logger.info(
                f"Verification resend requested for non-existent email: {email_request.email}"
            )
            return {
                "message": "If the email exists and is unverified, a new verification link has been sent"
            }

        if user.is_verified:
            logger.info(
                f"Verification resend requested for already verified user: {email_request.email}"
            )
            return {"message": "Email already verified"}

        # Create new verification token
        verification_token = create_access_token(
            data={"sub": user.email, "type": "verification"},
            expires_delta=timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS),
        )

        user.verification_token = verification_token
        db.commit()

        # Send verification email
        try:
            await send_verification_email(user.email, verification_token)
            logger.info(f"Verification email resent to {user.email}")
        except Exception as e:
            logger.error(f"Failed to resend verification email: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send verification email",
            )

        return {
            "message": "If the email exists and is unverified, a new verification link has been sent"
        }

    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during verification resend: {str(e)}")
        db.rollback()
        return {
            "message": "If the email exists and is unverified, a new verification link has been sent"
        }
    except Exception as e:
        logger.exception(f"Unexpected error during verification resend: {str(e)}")
        return {
            "message": "If the email exists and is unverified, a new verification link has been sent"
        }
