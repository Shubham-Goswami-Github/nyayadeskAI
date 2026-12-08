
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models import User, UserRole, UserDistrictAssignment


def get_user_roles(
    user: User,
    db: Session
) -> list[str]:

    assignments = (
        db.query(UserRole)
        .filter(UserRole.user_id == user.id)
        .all()
    )

    return [
        assignment.role.name
        for assignment in assignments
    ]


def get_user_district_ids(
    user: User,
    db: Session
) -> list[int]:

    assignments = (
        db.query(UserDistrictAssignment)
        .filter(UserDistrictAssignment.user_id == user.id)
        .all()
    )

    return [
        assignment.district_id
        for assignment in assignments
    ]


def require_roles(*allowed_roles: str):

    def role_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:

        user_roles = get_user_roles(current_user, db)

        if not any(role in allowed_roles for role in user_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action"
            )

        return current_user

    return role_checker


def get_accessible_district_ids(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> list[int] | None:

    roles = get_user_roles(current_user, db)

    if current_user.is_superuser or "State Admin" in roles:
        return None

    if not any(
        role in roles
        for role in ["District Admin", "District Officer"]
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="District access is not permitted"
        )

    district_ids = get_user_district_ids(current_user, db)

    if not district_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No district has been assigned to your account"
        )

    return district_ids
