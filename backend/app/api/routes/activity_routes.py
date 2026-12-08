
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Case, CaseActivity
from app.schemas.activity_schema import (
    ActivityCreate,
    ActivityUpdate,
    ActivityResponse
)
from app.core.permissions import get_accessible_district_ids


router = APIRouter(
    prefix="/activities",
    tags=["Case Activity Management"]
)


def get_accessible_case(
    case_id: int,
    db: Session,
    district_ids: list[int] | None
):
    query = select(Case).where(Case.id == case_id)

    if district_ids is not None:
        query = query.where(Case.district_id.in_(district_ids))

    case = db.scalar(query)

    if not case:
        raise HTTPException(
            status_code=404,
            detail="Case not found or you do not have access to it."
        )

    return case


def get_accessible_activity(
    activity_id: int,
    db: Session,
    district_ids: list[int] | None
):
    query = (
        select(CaseActivity)
        .join(Case, CaseActivity.case_id == Case.id)
        .where(CaseActivity.id == activity_id)
    )

    if district_ids is not None:
        query = query.where(Case.district_id.in_(district_ids))

    activity = db.scalar(query)

    if not activity:
        raise HTTPException(
            status_code=404,
            detail="Activity not found or you do not have access to it."
        )

    return activity


# Create activity
@router.post(
    "/case/{case_id}",
    response_model=ActivityResponse,
    status_code=status.HTTP_201_CREATED
)
def create_activity(
    case_id: int,
    activity_data: ActivityCreate,
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    get_accessible_case(case_id, db, district_ids)

    activity = CaseActivity(
        case_id=case_id,
        **activity_data.model_dump()
    )

    db.add(activity)
    db.commit()
    db.refresh(activity)

    return activity


# Get activities of an accessible case
@router.get(
    "/case/{case_id}",
    response_model=list[ActivityResponse]
)
def get_case_activities(
    case_id: int,
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    get_accessible_case(case_id, db, district_ids)

    activities = db.scalars(
        select(CaseActivity)
        .where(
            CaseActivity.case_id == case_id,
            CaseActivity.is_deleted.is_(False)
        )
        .order_by(CaseActivity.activity_date.desc())
    ).all()

    return activities


# Update activity
@router.put("/{activity_id}", response_model=ActivityResponse)
def update_activity(
    activity_id: int,
    activity_data: ActivityUpdate,
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    activity = get_accessible_activity(activity_id, db, district_ids)

    if activity.is_deleted:
        raise HTTPException(
            status_code=404,
            detail="Activity not found."
        )

    update_data = activity_data.model_dump(exclude_unset=True)

    activity_date = update_data.get(
        "activity_date",
        activity.activity_date
    )

    next_hearing_date = update_data.get(
        "next_hearing_date",
        activity.next_hearing_date
    )

    if (
        next_hearing_date is not None
        and next_hearing_date < activity_date
    ):
        raise HTTPException(
            status_code=422,
            detail="Next hearing date cannot be before activity date."
        )

    for field, value in update_data.items():
        setattr(activity, field, value)

    db.commit()
    db.refresh(activity)

    return activity


# Soft-delete activity
@router.delete("/{activity_id}")
def soft_delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    activity = get_accessible_activity(activity_id, db, district_ids)

    if activity.is_deleted:
        raise HTTPException(
            status_code=400,
            detail="Activity is already deleted."
        )

    activity.is_deleted = True
    db.commit()

    return {
        "message": "Activity deleted successfully.",
        "activity_id": activity.id,
        "is_deleted": True
    }
