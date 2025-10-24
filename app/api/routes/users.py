from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.core.database import get_db
from app.core.security import get_password_hash, verify_password
from app.models.user import User
from app.schemas.user import UserResponse, UserUpdate, UserDelete
from app.api.dependencies import get_current_active_user
from pydantic import ValidationError
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """Get current user profile."""
    logger.info(f"Profile retrieved for user: {current_user.email} (ID: {current_user.id})")
    return current_user

@router.put("/me", response_model=UserResponse)
async def update_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update current user profile."""
    logger.info(f"Profile update attempt for user: {current_user.email} (ID: {current_user.id})")
    
    try:
        changes = []
        
        # Update email if provided
        if user_update.email and user_update.email != current_user.email:
            logger.info(f"Email change requested from {current_user.email} to {user_update.email}")
            
            # Check if email is already taken
            existing_user = db.query(User).filter(
                User.email == user_update.email,
                User.id != current_user.id
            ).first()
            
            if existing_user:
                logger.warning(f"Email update failed: {user_update.email} already in use")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already in use"
                )
            
            old_email = current_user.email
            current_user.email = user_update.email
            changes.append(f"email: {old_email} -> {user_update.email}")
        
        # Update password if provided
        if user_update.password:
            logger.info(f"Password change requested for user: {current_user.email}")
            
            # Verify current password (now required by schema)
            if not user_update.current_password:
                logger.warning(f"Password update failed: Current password not provided for {current_user.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is required to change password"
                )
            
            if not verify_password(user_update.current_password, current_user.hashed_password):
                logger.warning(f"Password update failed: Invalid current password for {current_user.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current password is incorrect"
                )
            
            # Check if new password is different from current
            if verify_password(user_update.password, current_user.hashed_password):
                logger.warning(f"Password update failed: New password same as current for {current_user.email}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="New password must be different from current password"
                )
            
            current_user.hashed_password = get_password_hash(user_update.password)
            changes.append("password updated")
        
        if not changes:
            logger.info(f"No changes detected for user: {current_user.email}")
            return current_user
        
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"Profile updated successfully for user {current_user.email} (ID: {current_user.id}): {', '.join(changes)}")
        return current_user
        
    except HTTPException:
        raise
    except ValidationError as e:
        logger.warning(f"Validation error during profile update for user {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    except SQLAlchemyError as e:
        logger.error(f"Database error during profile update for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during profile update"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during profile update for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_account(
    delete_request: UserDelete,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete (deactivate) current user account with password confirmation."""
    logger.warning(f"Account deletion requested for user: {current_user.email} (ID: {current_user.id})")
    
    try:
        # Verify password before deletion
        if not verify_password(delete_request.password, current_user.hashed_password):
            logger.warning(f"Account deletion failed: Invalid password for {current_user.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password"
            )
        
        # Soft delete: deactivate account instead of hard delete
        # This preserves data integrity and allows account recovery
        current_user.is_active = False
        db.commit()
        
        logger.info(f"Account deactivated for user: {current_user.email} (ID: {current_user.id})")
        return None
        
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error during account deletion for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during account deletion"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during account deletion for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

@router.post("/me/reactivate", response_model=UserResponse)
async def reactivate_user_account(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Reactivate a deactivated account."""
    logger.info(f"Account reactivation requested for user: {current_user.email} (ID: {current_user.id})")
    
    try:
        if current_user.is_active:
            logger.info(f"Account already active for user: {current_user.email}")
            return current_user
        
        current_user.is_active = True
        db.commit()
        db.refresh(current_user)
        
        logger.info(f"Account reactivated for user: {current_user.email} (ID: {current_user.id})")
        return current_user
        
    except SQLAlchemyError as e:
        logger.error(f"Database error during account reactivation for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during account reactivation"
        )
    except Exception as e:
        logger.exception(f"Unexpected error during account reactivation for user {current_user.email}: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )