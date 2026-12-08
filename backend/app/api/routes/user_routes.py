
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import (
    District,
    Role,
    User,
    UserDistrictAssignment,
    UserRole,
)
from app.core.dependencies import get_current_user
from app.core.permissions import (
    get_accessible_district_ids,
    get_user_district_ids,
    get_user_roles,
)
from app.core.security import hash_password
from app.schemas.user_schema import (
    UserCreate,
    UserResponse,
    UserUpdate,
)


router = APIRouter(
    prefix="/api/v1/users",
    tags=["User Management"]
)


def build_user_response(user, db, visible_district_ids=None):
    roles = get_user_roles(user, db)
    district_ids = get_user_district_ids(user, db)

    if visible_district_ids is not None:
        district_ids = [
            district_id
            for district_id in district_ids
            if district_id in visible_district_ids
        ]

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "roles": roles,
        "district_ids": district_ids,
    }


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    current_roles = get_user_roles(current_user, db)

    if "State Admin" not in current_roles and "District Admin" not in current_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create users.",
        )

    if (
        "District Admin" in current_roles
        and user_data.role != "District Officer"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="District Admin can create only District Officers.",
        )

    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    requested_district_ids = set(user_data.district_ids)

    if len(requested_district_ids) != len(user_data.district_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Duplicate district IDs are not allowed.",
        )

    districts = db.query(District).filter(
        District.id.in_(requested_district_ids),
        District.is_active.is_(True),
    ).all()

    if len(districts) != len(requested_district_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more districts are invalid or inactive.",
        )

    if accessible_district_ids is not None:
        allowed_ids = set(accessible_district_ids)

        if not requested_district_ids.issubset(allowed_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot assign users to another district.",
            )

    role = db.query(Role).filter(
        Role.name == user_data.role
    ).first()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Requested role does not exist.",
        )

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=str(user_data.email).lower(),
        password_hash=hash_password(user_data.password),
        is_active=True,
        is_superuser=False,
    )

    db.add(new_user)
    db.flush()

    db.add(
        UserRole(
            user_id=new_user.id,
            role_id=role.id,
        )
    )

    for district_id in requested_district_ids:
        db.add(
            UserDistrictAssignment(
                user_id=new_user.id,
                district_id=district_id,
            )
        )

    db.commit()
    db.refresh(new_user)

    return build_user_response(new_user, db)


@router.get("/", response_model=list[UserResponse])
def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    current_roles = get_user_roles(current_user, db)

    if "State Admin" in current_roles:
        users = db.query(User).order_by(User.id).all()

        return [
            build_user_response(user, db)
            for user in users
        ]

    if "District Admin" not in current_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view users.",
        )

    users = (
        db.query(User)
        .join(
            UserDistrictAssignment,
            UserDistrictAssignment.user_id == User.id,
        )
        .filter(
            UserDistrictAssignment.district_id.in_(
                accessible_district_ids
            )
        )
        .distinct()
        .order_by(User.id)
        .all()
    )

    visible_ids = set(accessible_district_ids)

    return [
        build_user_response(user, db, visible_ids)
        for user in users
    ]


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    current_roles = get_user_roles(current_user, db)

    if "State Admin" not in current_roles and "District Admin" not in current_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update users.",
        )

    target_user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    target_roles = get_user_roles(target_user, db)

    if "District Admin" in current_roles and "State Admin" not in current_roles:
        if "District Officer" not in target_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="District Admin can update only District Officers.",
            )

        target_district_ids = set(
            get_user_district_ids(target_user, db)
        )

        if not target_district_ids.intersection(
            accessible_district_ids
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot update a user outside your district.",
            )

    update_data = user_data.model_dump(exclude_unset=True)

    if "full_name" in update_data and update_data["full_name"] is not None:
        target_user.full_name = update_data["full_name"].strip()

    if "is_active" in update_data and update_data["is_active"] is not None:
        if target_user.id == current_user.id and not update_data["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot deactivate your own account.",
            )

        target_user.is_active = update_data["is_active"]

    db.commit()
    db.refresh(target_user)

    visible_ids = (
        set(accessible_district_ids)
        if accessible_district_ids is not None
        else None
    )

    return build_user_response(target_user, db, visible_ids)
