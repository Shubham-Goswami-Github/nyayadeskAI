
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload, joinedload
from sqlalchemy import func

from app.db.session import get_db
from app.models import User, UserRole, UserDistrictAssignment
from app.schemas.auth_schema import LoginRequest, LoginResponse, UserResponse
from app.core.security import verify_password, create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):

    user = (
        db.query(User)
        .options(
            selectinload(User.user_roles).joinedload(UserRole.role),
            selectinload(User.district_assignments).joinedload(
                UserDistrictAssignment.district
            )
        )
        .filter(func.lower(User.email) == payload.email.lower())
        .first()
    )

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive"
        )

    roles = [
        assignment.role.name
        for assignment in user.user_roles
    ]

    districts = [
        assignment.district.name
        for assignment in user.district_assignments
    ]

    access_token = create_access_token(
        {"sub": str(user.id)}
    )

    user_response = UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        roles=roles,
        districts=districts
    )

    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )
