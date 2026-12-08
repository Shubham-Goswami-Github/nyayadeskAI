
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from app.services.audit_service import log_audit
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import (
    Case,
    CaseParty,
    CaseHearing,
    CaseCorrespondence,
    CaseDocument,
    User,
)
from app.core.dependencies import get_current_user
from app.core.permissions import get_accessible_district_ids

from app.schemas.case_detail_schema import (
    CasePartyCreate,
    CasePartyUpdate,
    CasePartyResponse,
    CaseHearingCreate,
    CaseHearingUpdate,
    CaseHearingResponse,
    CaseCorrespondenceCreate,
    CaseCorrespondenceUpdate,
    CaseCorrespondenceResponse,
)


router = APIRouter(prefix="/api/v1", tags=["Case Details"])


def get_scoped_case(case_id: int, db: Session, accessible_district_ids):
    case = db.query(Case).filter(Case.id == case_id).first()

    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case not found."
        )

    if (
        accessible_district_ids is not None
        and case.district_id not in accessible_district_ids
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this case."
        )

    return case


def validate_required_fields(update_data: dict, required_fields: set):
    for field in required_fields:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{field} cannot be null."
            )


def record_audit(
    db: Session,
    request: Request,
    current_user: User,
    action: str,
    entity_type: str,
    entity_id: int,
    case_id: int,
    description: str,
):
    log_audit(
        db=db,
        user_id=current_user.id,
        case_id=case_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        description=description,
        ip_address=request.client.host if request.client else None,
    )

def soft_delete_record(record, db: Session):
    record.deleted_at = datetime.now(timezone.utc)
    db.commit()


# ---------------- CASE PARTIES ----------------

@router.post(
    "/cases/{case_id}/parties",
    response_model=CasePartyResponse,
    status_code=status.HTTP_201_CREATED
)
def create_case_party(
    case_id: int,
    request: Request,
    party_data: CasePartyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    party = CaseParty(
        case_id=case_id,
        **party_data.model_dump()
    )

    db.add(party)
    db.flush()

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="CREATE",
        entity_type="CaseParty",
        entity_id=party.id,
        case_id=case_id,
        description=f"Party created: {party.party_name}",
    )

    db.commit()
    db.refresh(party)

    return party



@router.get(
    "/cases/{case_id}/parties",
    response_model=list[CasePartyResponse]
)
def get_case_parties(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    return (
        db.query(CaseParty)
        .filter(
            CaseParty.case_id == case_id,
            CaseParty.deleted_at.is_(None)
        )
        .order_by(CaseParty.id)
        .all()
    )


@router.patch(
    "/parties/{party_id}",
    response_model=CasePartyResponse
)

@router.patch(
    "/parties/{party_id}",
    response_model=CasePartyResponse
)
def update_case_party(
    party_id: int,
    request: Request,
    party_data: CasePartyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    party = db.query(CaseParty).filter(
        CaseParty.id == party_id,
        CaseParty.deleted_at.is_(None)
    ).first()

    if not party:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Party not found."
        )

    get_scoped_case(party.case_id, db, accessible_district_ids)

    update_data = party_data.model_dump(exclude_unset=True)

    validate_required_fields(
        update_data,
        {"party_type", "party_name"}
    )

    for field, value in update_data.items():
        setattr(party, field, value)

    if update_data:
        record_audit(
            db=db,
            request=request,
            current_user=current_user,
            action="UPDATE",
            entity_type="CaseParty",
            entity_id=party.id,
            case_id=party.case_id,
            description=(
                f"Party updated: {party.party_name}. "
                f"Updated fields: {', '.join(update_data.keys())}"
            ),
        )

    db.commit()
    db.refresh(party)

    return party


@router.delete("/parties/{party_id}")
def delete_case_party(
    party_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    party = db.query(CaseParty).filter(
        CaseParty.id == party_id,
        CaseParty.deleted_at.is_(None)
    ).first()

    if not party:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Party not found."
        )

    get_scoped_case(party.case_id, db, accessible_district_ids)

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="DELETE",
        entity_type="CaseParty",
        entity_id=party.id,
        case_id=party.case_id,
        description=f"Party soft-deleted: {party.party_name}",
    )

    soft_delete_record(party, db)

    return {"message": "Party deleted successfully."}


# ---------------- CASE HEARINGS ----------------


@router.post(
    "/cases/{case_id}/hearings",
    response_model=CaseHearingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_case_hearing(
    case_id: int,
    request: Request,
    hearing_data: CaseHearingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    hearing = CaseHearing(
        case_id=case_id,
        **hearing_data.model_dump()
    )

    db.add(hearing)
    db.flush()

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="CREATE",
        entity_type="CaseHearing",
        entity_id=hearing.id,
        case_id=case_id,
        description=f"Hearing created for case ID: {case_id}",
    )

    db.commit()
    db.refresh(hearing)

    return hearing


@router.get(
    "/cases/{case_id}/hearings",
    response_model=list[CaseHearingResponse]
)
def get_case_hearings(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    return (
        db.query(CaseHearing)
        .filter(
            CaseHearing.case_id == case_id,
            CaseHearing.deleted_at.is_(None)
        )
        .order_by(CaseHearing.hearing_date.desc())
        .all()
    )


@router.patch(
    "/hearings/{hearing_id}",
    response_model=CaseHearingResponse
)
def update_case_hearing(
    hearing_id: int,
    hearing_data: CaseHearingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    hearing = db.query(CaseHearing).filter(
        CaseHearing.id == hearing_id,
        CaseHearing.deleted_at.is_(None)
    ).first()

    if not hearing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hearing not found."
        )

    get_scoped_case(hearing.case_id, db, accessible_district_ids)

    update_data = hearing_data.model_dump(exclude_unset=True)

    validate_required_fields(
        update_data,
        {"hearing_date"}
    )

    for field, value in update_data.items():
        setattr(hearing, field, value)

    db.commit()
    db.refresh(hearing)

    return hearing



@router.delete("/hearings/{hearing_id}")
def delete_case_hearing(
    hearing_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    hearing = db.query(CaseHearing).filter(
        CaseHearing.id == hearing_id,
        CaseHearing.deleted_at.is_(None)
    ).first()

    if not hearing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hearing not found."
        )

    get_scoped_case(hearing.case_id, db, accessible_district_ids)

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="DELETE",
        entity_type="CaseHearing",
        entity_id=hearing.id,
        case_id=hearing.case_id,
        description=f"Hearing soft-deleted for case ID: {hearing.case_id}",
    )

    soft_delete_record(hearing, db)

    return {"message": "Hearing deleted successfully."}

# ---------------- CASE CORRESPONDENCE ----------------

@router.post(
    "/cases/{case_id}/correspondence",
    response_model=CaseCorrespondenceResponse,
    status_code=status.HTTP_201_CREATED
)

def create_case_correspondence(
    case_id: int,
    request: Request,
    correspondence_data: CaseCorrespondenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    if correspondence_data.document_id is not None:
        document = db.query(CaseDocument).filter(
            CaseDocument.id == correspondence_data.document_id,
            CaseDocument.case_id == case_id,
            CaseDocument.is_deleted.is_(False)
        ).first()

        if not document:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document does not belong to this case or is unavailable."
            )

    correspondence = CaseCorrespondence(
        case_id=case_id,
        **correspondence_data.model_dump()
    )

    db.add(correspondence)
    db.flush()

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="CREATE",
        entity_type="CaseCorrespondence",
        entity_id=correspondence.id,
        case_id=case_id,
        description=f"Correspondence created for case ID: {case_id}",
    )

    db.commit()
    db.refresh(correspondence)

    return correspondence


@router.get(
    "/cases/{case_id}/correspondence",
    response_model=list[CaseCorrespondenceResponse]
)
def get_case_correspondence(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    get_scoped_case(case_id, db, accessible_district_ids)

    return (
        db.query(CaseCorrespondence)
        .filter(
            CaseCorrespondence.case_id == case_id,
            CaseCorrespondence.deleted_at.is_(None)
        )
        .order_by(CaseCorrespondence.id.desc())
        .all()
    )



@router.patch(
    "/correspondence/{correspondence_id}",
    response_model=CaseCorrespondenceResponse
)
def update_case_correspondence(
    correspondence_id: int,
    request: Request,
    correspondence_data: CaseCorrespondenceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    correspondence = db.query(CaseCorrespondence).filter(
        CaseCorrespondence.id == correspondence_id,
        CaseCorrespondence.deleted_at.is_(None)
    ).first()

    if not correspondence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Correspondence not found."
        )

    get_scoped_case(
        correspondence.case_id,
        db,
        accessible_district_ids
    )

    update_data = correspondence_data.model_dump(exclude_unset=True)

    validate_required_fields(
        update_data,
        {"correspondence_type", "subject"}
    )

    if (
        "document_id" in update_data
        and update_data["document_id"] is not None
    ):
        document = db.query(CaseDocument).filter(
            CaseDocument.id == update_data["document_id"],
            CaseDocument.case_id == correspondence.case_id,
            CaseDocument.is_deleted.is_(False)
        ).first()

        if not document:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document does not belong to this case or is unavailable."
            )

    for field, value in update_data.items():
        setattr(correspondence, field, value)

    if update_data:
        record_audit(
            db=db,
            request=request,
            current_user=current_user,
            action="UPDATE",
            entity_type="CaseCorrespondence",
            entity_id=correspondence.id,
            case_id=correspondence.case_id,
            description=(
                f"Correspondence updated for case ID: {correspondence.case_id}. "
                f"Updated fields: {', '.join(update_data.keys())}"
            ),
        )

    db.commit()
    db.refresh(correspondence)

    return correspondence



@router.delete("/correspondence/{correspondence_id}")
def delete_case_correspondence(
    correspondence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    )
):
    correspondence = db.query(CaseCorrespondence).filter(
        CaseCorrespondence.id == correspondence_id,
        CaseCorrespondence.deleted_at.is_(None)
    ).first()

    if not correspondence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Correspondence not found."
        )

    get_scoped_case(
        correspondence.case_id,
        db,
        accessible_district_ids
    )

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="DELETE",
        entity_type="CaseCorrespondence",
        entity_id=correspondence.id,
        case_id=correspondence.case_id,
        description=(
            f"Correspondence soft-deleted for case ID: "
            f"{correspondence.case_id}"
        ),
    )

    soft_delete_record(correspondence, db)

    return {"message": "Correspondence deleted successfully."}

# =========================
# RESTORE SOFT-DELETED PARTY
# =========================


@router.patch("/parties/{party_id}/restore")
def restore_party(
    party_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    party = db.query(CaseParty).filter(
        CaseParty.id == party_id,
        CaseParty.deleted_at.is_not(None)
    ).first()

    if not party:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deleted party not found."
        )

    get_scoped_case(party.case_id, db, accessible_district_ids)

    party.deleted_at = None

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="RESTORE",
        entity_type="CaseParty",
        entity_id=party.id,
        case_id=party.case_id,
        description=f"Party restored: {party.party_name}",
    )

    db.commit()

    return {"message": "Party restored successfully."}

# =========================
# RESTORE SOFT-DELETED HEARING
# =========================

@router.patch("/hearings/{hearing_id}/restore")
def restore_hearing(
    hearing_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    hearing = db.query(CaseHearing).filter(
        CaseHearing.id == hearing_id,
        CaseHearing.deleted_at.is_not(None)
    ).first()

    if not hearing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deleted hearing not found."
        )

    get_scoped_case(hearing.case_id, db, accessible_district_ids)

    hearing.deleted_at = None

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="RESTORE",
        entity_type="CaseHearing",
        entity_id=hearing.id,
        case_id=hearing.case_id,
        description=f"Hearing restored for case ID: {hearing.case_id}",
    )

    db.commit()

    return {"message": "Hearing restored successfully."}


# =========================
# RESTORE SOFT-DELETED CORRESPONDENCE
# =========================


@router.patch("/correspondence/{correspondence_id}/restore")
def restore_correspondence(
    correspondence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    accessible_district_ids: list[int] | None = Depends(
        get_accessible_district_ids
    ),
):
    correspondence = db.query(CaseCorrespondence).filter(
        CaseCorrespondence.id == correspondence_id,
        CaseCorrespondence.deleted_at.is_not(None)
    ).first()

    if not correspondence:
        raise HTTPException(
            status_code=404,
            detail="Deleted correspondence not found."
        )

    get_scoped_case(
        correspondence.case_id,
        db,
        accessible_district_ids
    )

    correspondence.deleted_at = None

    record_audit(
        db=db,
        request=request,
        current_user=current_user,
        action="RESTORE",
        entity_type="CaseCorrespondence",
        entity_id=correspondence.id,
        case_id=correspondence.case_id,
        description=(
            f"Correspondence restored for case ID: "
            f"{correspondence.case_id}"
        ),
    )

    db.commit()

    return {"message": "Correspondence restored successfully."}
