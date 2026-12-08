
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Case, District, User
from app.schemas.case_schema import CaseCreate, CaseUpdate, CaseResponse
from app.core.dependencies import get_current_user
from app.core.permissions import (
    get_accessible_district_ids,
    require_roles,
)
from app.services.audit_service import log_audit

router = APIRouter(
    prefix="/cases",
    tags=["Case Management"]
)


def get_scoped_case(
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


# Create a new case
@router.post(
    "/",
    response_model=CaseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_case(
    request: Request,
    case_data: CaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    if not case_data.district_id:
        raise HTTPException(
            status_code=400,
            detail="District selection is required."
        )

    if district_ids is not None and case_data.district_id not in district_ids:
        raise HTTPException(
            status_code=403,
            detail="You cannot create cases in this district."
        )

    district = db.get(District, case_data.district_id)

    if not district or not district.is_active:
        raise HTTPException(
            status_code=400,
            detail="Invalid or inactive district."
        )

    existing_case = db.scalar(
        select(Case).where(Case.case_number == case_data.case_number)
    )

    if existing_case:
        raise HTTPException(
            status_code=409,
            detail="A case with this case number already exists."
        )

    new_case = Case(**case_data.model_dump())

    db.add(new_case)
    db.flush()

    log_audit(
        db=db,
        user_id=current_user.id,
        case_id=new_case.id,
        action="CREATE",
        entity_type="Case",
        entity_id=new_case.id,
        description=f"Case created: {new_case.case_number}",
        ip_address=request.client.host if request.client else None
    )

    db.commit()
    db.refresh(new_case)

    return new_case


# Get all accessible cases
@router.get("/", response_model=list[CaseResponse])
def get_all_cases(
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    query = select(Case).order_by(Case.id.desc())

    if district_ids is not None:
        query = query.where(Case.district_id.in_(district_ids))

    return db.scalars(query).all()


# Get a particular accessible case
@router.get("/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: int,
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    return get_scoped_case(case_id, db, district_ids)


# Update an accessible case
@router.put("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: int,
    request: Request,
    case_data: CaseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    case = get_scoped_case(case_id, db, district_ids)

    update_data = case_data.model_dump(exclude_unset=True)

    if "district_id" in update_data:
        new_district_id = update_data["district_id"]

        if new_district_id is None:
            raise HTTPException(
                status_code=400,
                detail="A case must belong to a district."
            )

        if district_ids is not None and new_district_id not in district_ids:
            raise HTTPException(
                status_code=403,
                detail="You cannot move this case to the selected district."
            )

        district = db.get(District, new_district_id)

        if not district or not district.is_active:
            raise HTTPException(
                status_code=400,
                detail="Invalid or inactive district."
            )

    for field, value in update_data.items():
        setattr(case, field, value)

    if update_data:
        log_audit(
            db=db,
            user_id=current_user.id,
            case_id=case.id,
            action="UPDATE",
            entity_type="Case",
            entity_id=case.id,
            description=(
                f"Case {case.case_number} updated. "
                f"Updated fields: {', '.join(update_data.keys())}"
            ),
            ip_address=request.client.host if request.client else None
        )

    db.commit()
    db.refresh(case)

    return case


# Delete a case - State Admin only
@router.delete("/{case_id}")
def delete_case(
    case_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("State Admin"))
):
    case = db.get(Case, case_id)

    if not case:
        raise HTTPException(
            status_code=404,
            detail="Case not found."
        )

    log_audit(
        db=db,
        user_id=current_user.id,
        case_id=case.id,
        action="DELETE",
        entity_type="Case",
        entity_id=case.id,
        description=(
            f"Case permanently deleted. "
            f"Case ID: {case.id}, Case Number: {case.case_number}"
        ),
        ip_address=request.client.host if request.client else None
    )

    db.delete(case)
    db.commit()

    return {
        "message": "Case deleted successfully."
    }
