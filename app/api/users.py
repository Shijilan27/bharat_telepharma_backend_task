from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserResponse, UserUpdate, UserList
from app.core.dependencies import get_current_user, get_current_patient
from app.utils.logger import log_request, log_error

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    try:
        log_request("GET", "/users/me", status.HTTP_200_OK, current_user.id)
        return current_user
    except Exception as e:
        log_error(e, "get user profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user profile"""
    try:
        # Update user fields
        if user_update.name is not None:
            current_user.name = user_update.name
        if user_update.email is not None:
            # Check if email is already taken
            existing_user = db.query(User).filter(
                User.email == user_update.email,
                User.id != current_user.id
            ).first()
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered"
                )
            current_user.email = user_update.email
        
        db.commit()
        db.refresh(current_user)
        
        log_request("PUT", "/users/me", status.HTTP_200_OK, current_user.id)
        return current_user
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(e, "update user profile")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/doctors", response_model=List[UserList])
async def get_doctors(current_user: User = Depends(get_current_patient), db: Session = Depends(get_db)):
    """Get list of all doctors (patients only)"""
    try:
        doctors = db.query(User).filter(User.role == UserRole.DOCTOR).all()
        
        log_request("GET", "/users/doctors", status.HTTP_200_OK, current_user.id)
        return doctors
        
    except Exception as e:
        log_error(e, "get doctors list")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        ) 