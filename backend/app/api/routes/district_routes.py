
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import District, User
from app.core.dependencies import get_current_user
from app.core.permissions import (
    get_accessible_district_ids,
    get_user_roles,
)
from app.schemas.district_schema import (
    DistrictResponse,
    DistrictUpdate,
)

router = APIRouter(
    prefix="/api/v1/districts",
    tags=["District Management"]
)


@router.get("/", response_model=list[DistrictResponse])
def get_districts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    query = db.query(District)

    if accessible_district_ids is not None:
        query = query.filter(
            District.id.in_(accessible_district_ids)
        )

    return query.order_by(District.name).all()


@router.get("/{district_id}", response_model=DistrictResponse)
def get_district(
    district_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    district = db.query(District).filter(
        District.id == district_id
    ).first()

    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="District not found."
        )

    if (
        accessible_district_ids is not None
        and district.id not in accessible_district_ids
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this district."
        )

    return district


@router.put("/{district_id}", response_model=DistrictResponse)
def update_district(
    district_id: int,
    district_data: DistrictUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    roles = get_user_roles(current_user, db)

    if "State Admin" not in roles and "District Admin" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update districts."
        )

    district = db.query(District).filter(
        District.id == district_id
    ).first()

    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="District not found."
        )

    if (
        accessible_district_ids is not None
        and district.id not in accessible_district_ids
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update this district."
        )

    update_data = district_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if value is not None:
            setattr(district, field, value)

    db.commit()
    db.refresh(district)

    return district
