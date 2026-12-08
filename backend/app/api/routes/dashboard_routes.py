
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Case, CaseDocument, CaseActivity
from app.core.permissions import get_accessible_district_ids


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/statistics")
def get_dashboard_statistics(
    db: Session = Depends(get_db),
    district_ids: list[int] | None = Depends(get_accessible_district_ids)
):
    today = date.today()

    # Case statistics
    case_filter = select(Case.id)

    if district_ids is not None:
        case_filter = case_filter.where(
            Case.district_id.in_(district_ids)
        )

    total_cases = db.scalar(
        select(func.count(Case.id))
        .where(Case.id.in_(case_filter))
    ) or 0

    pending_cases = db.scalar(
        select(func.count(Case.id))
        .where(
            Case.id.in_(case_filter),
            Case.status == "Pending"
        )
    ) or 0

    under_review_cases = db.scalar(
        select(func.count(Case.id))
        .where(
            Case.id.in_(case_filter),
            Case.status == "Under Review"
        )
    ) or 0

    disposed_cases = db.scalar(
        select(func.count(Case.id))
        .where(
            Case.id.in_(case_filter),
            Case.status == "Disposed"
        )
    ) or 0

    # Document statistics
    document_query = (
        select(func.count(CaseDocument.id))
        .join(Case, Case.id == CaseDocument.case_id)
        .where(CaseDocument.is_deleted.is_(False))
    )

    if district_ids is not None:
        document_query = document_query.where(
            Case.district_id.in_(district_ids)
        )

    total_documents = db.scalar(document_query) or 0

    # Hearing statistics
    hearing_query = (
        select(func.count(CaseActivity.id))
        .join(Case, Case.id == CaseActivity.case_id)
        .where(
            CaseActivity.is_deleted.is_(False),
            CaseActivity.next_hearing_date >= today
        )
    )

    if district_ids is not None:
        hearing_query = hearing_query.where(
            Case.district_id.in_(district_ids)
        )

    upcoming_hearings = db.scalar(hearing_query) or 0

    todays_hearings = db.scalar(
        hearing_query.where(
            CaseActivity.next_hearing_date == today
        )
    ) or 0

    return {
        "total_cases": total_cases,
        "pending_cases": pending_cases,
        "under_review_cases": under_review_cases,
        "disposed_cases": disposed_cases,
        "total_documents": total_documents,
        "upcoming_hearings": upcoming_hearings,
        "todays_hearings": todays_hearings
    }
