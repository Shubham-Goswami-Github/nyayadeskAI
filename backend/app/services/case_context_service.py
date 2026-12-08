
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import (
    Case,
    CaseDocument,
    CaseActivity,
    District,
    CaseParty,
    CaseHearing,
    CaseCorrespondence,
)
from app.services.document_extraction_service import extract_document_text


STORAGE_DIR = Path("storage/case_documents").resolve()

MAX_DOCUMENT_CHARS = 12000
MAX_TOTAL_DOCUMENT_CHARS = 40000
MAX_DISTRICT_DOCUMENT_CHARS = 60000
MAX_RECENT_CASES = 30


def extract_safe_document_content(document, remaining_chars):
    """Extract document text only from the configured storage directory."""

    if remaining_chars <= 0:
        return "", 0

    try:
        file_path = Path(document.storage_path).resolve()

        if not file_path.is_relative_to(STORAGE_DIR):
            return "[Document skipped: Invalid storage path.]", 0

        if not file_path.is_file():
            return "[Document file is missing from storage.]", 0

        extracted_text = extract_document_text(str(file_path))

        allowed_chars = min(
            MAX_DOCUMENT_CHARS,
            remaining_chars
        )

        extracted_text = extracted_text[:allowed_chars]

        if not extracted_text.strip():
            return "[No readable text extracted.]", 0

        return extracted_text, len(extracted_text)

    except Exception as error:
        print(
            f"Document extraction failed for "
            f"document ID {document.id}: {error}"
        )
        return "[Document content could not be extracted.]", 0


def get_case_context(case_id: int, db: Session) -> str | None:
    """Fetch complete information for one selected case."""

    case = db.get(Case, case_id)

    if not case:
        return None

    documents = db.scalars(
        select(CaseDocument)
        .where(
            CaseDocument.case_id == case_id,
            CaseDocument.is_deleted.is_(False)
        )
        .order_by(CaseDocument.uploaded_at.desc())
    ).all()

    activities = db.scalars(
        select(CaseActivity)
        .where(
            CaseActivity.case_id == case_id,
            CaseActivity.is_deleted.is_(False)
        )
        .order_by(CaseActivity.activity_date.desc())
    ).all()

    parties = db.scalars(
    select(CaseParty)
    .where(
        CaseParty.case_id == case_id,
        CaseParty.deleted_at.is_(None)
    )
    .order_by(CaseParty.id)
).all()

    hearings = db.scalars(
    select(CaseHearing)
    .where(
        CaseHearing.case_id == case_id,
        CaseHearing.deleted_at.is_(None)
    )
    .order_by(CaseHearing.hearing_date.desc())
).all()

    correspondence = db.scalars(
    select(CaseCorrespondence)
    .where(
        CaseCorrespondence.case_id == case_id,
        CaseCorrespondence.deleted_at.is_(None)
    )
    .order_by(CaseCorrespondence.correspondence_date.desc())
).all()

    context = f"""
CASE INFORMATION

Case ID: {case.id}
Case Number: {case.case_number}
Case Filing Number: {case.case_filing_number or "Not provided"}
File Number: {case.file_number or "Not provided"}
Case Year: {case.case_year or "Not provided"}
Case Title: {case.case_title}
Case Type: {case.case_type}
Category: {case.case_category or "Not provided"}
Subject: {case.subject or "Not provided"}
Court: {case.court_name or "Not provided"}
Court Location: {case.court_location or "Not provided"}
Judge: {case.judge_name or "Not provided"}
Petitioner: {case.petitioner}
Respondent: {case.respondent}
Filing Date: {case.filing_date or "Not provided"}
Next Hearing: {case.next_hearing_date or "Not scheduled"}
Case Stage: {case.case_stage or "Not provided"}
Status: {case.status}
Description: {case.description or "Not provided"}

CASE PARTIES
"""

    for party in parties:
        context += f"""
Party Type: {party.party_type}
Party Name: {party.party_name}
Advocate: {party.advocate_name or "Not provided"}
Advocate Email: {party.advocate_email or "Not provided"}
Advocate Phone: {party.advocate_phone or "Not provided"}
Address: {party.address or "Not provided"}
"""

    if not parties:
        context += "No additional party records available.\n"

    context += "\nHEARING HISTORY\n"

    for hearing in hearings:
        context += f"""
Hearing Date: {hearing.hearing_date}
Judge: {hearing.judge_name or "Not provided"}
Stage: {hearing.hearing_stage or "Not provided"}
Purpose: {hearing.purpose or "Not provided"}
Outcome: {hearing.outcome or "Not provided"}
Next Hearing: {hearing.next_hearing_date or "Not scheduled"}
Remarks: {hearing.remarks or "Not provided"}
"""

    if not hearings:
        context += "No separate hearing records available.\n"

    context += "\nCORRESPONDENCE RECORDS\n"

    for item in correspondence:
        context += f"""
Reference Number: {item.reference_number or "Not provided"}
Type: {item.correspondence_type}
Subject: {item.subject}
Sender: {item.sender or "Not provided"}
Recipient: {item.recipient or "Not provided"}
Date: {item.correspondence_date or "Not provided"}
Description: {item.description or "Not provided"}
Related Document ID: {item.document_id or "Not linked"}
"""

    if not correspondence:
        context += "No correspondence records available.\n"

    context += "\nUPLOADED DOCUMENTS AND CONTENT\n"

    total_chars = 0

    for document in documents:
        context += f"""
Document ID: {document.id}
Title: {document.document_title}
Type: {document.document_type}
Filename: {document.original_filename}
Description: {document.description or "Not provided"}
Uploaded At: {document.uploaded_at}
"""

        extracted_text, used_chars = extract_safe_document_content(
            document,
            MAX_TOTAL_DOCUMENT_CHARS - total_chars
        )

        context += f"""
Document Content:
--- START OF UNTRUSTED DOCUMENT DATA ---
{extracted_text}
--- END OF UNTRUSTED DOCUMENT DATA ---
"""

        total_chars += used_chars

        if total_chars >= MAX_TOTAL_DOCUMENT_CHARS:
            context += "Document extraction limit reached.\n"
            break

    if not documents:
        context += "No active documents uploaded.\n"

    context += "\nCASE ACTIVITIES\n"

    for activity in activities:
        context += f"""
Activity Type: {activity.activity_type}
Title: {activity.title}
Description: {activity.description or "Not provided"}
Activity Date: {activity.activity_date}
Next Hearing: {activity.next_hearing_date or "Not scheduled"}
"""

    if not activities:
        context += "No activity records available.\n"

    return context.strip()


def get_general_case_context(db: Session) -> str:
    """Fetch database-wide statistics and recent cases."""

    total_cases = db.scalar(
        select(func.count(Case.id))
    ) or 0

    status_counts = db.execute(
        select(Case.status, func.count(Case.id))
        .group_by(Case.status)
        .order_by(Case.status)
    ).all()

    recent_cases = db.scalars(
        select(Case)
        .order_by(Case.updated_at.desc())
        .limit(MAX_RECENT_CASES)
    ).all()

    context = f"""
NYAYADESK DATABASE OVERVIEW

Total Registered Cases: {total_cases}

CASE STATUS SUMMARY
"""

    for status, count in status_counts:
        context += f"{status}: {count}\n"

    context += "\nRECENT CASE RECORDS\n"

    for case in recent_cases:
        context += f"""
Case ID: {case.id}
Case Number: {case.case_number}
Title: {case.case_title}
Type: {case.case_type}
Category: {case.case_category or "Not provided"}
Court: {case.court_name or "Not provided"}
Petitioner: {case.petitioner}
Respondent: {case.respondent}
Filing Date: {case.filing_date or "Not provided"}
Status: {case.status}
Description: {case.description or "Not provided"}
Last Updated: {case.updated_at}
"""

    if total_cases > len(recent_cases):
        context += (
            f"\nOnly the latest {len(recent_cases)} records are included "
            f"out of {total_cases} registered cases.\n"
        )

    return context.strip()


def get_district_case_context(
    district_id: int,
    db: Session
) -> str | None:
    """
    Fetch full district-level case context.

    The caller must enforce district authorization before calling
    this function. This function does not grant access permissions.
    """

    district = db.get(District, district_id)

    if not district or not district.is_active:
        return None

    cases = db.scalars(
        select(Case)
        .where(Case.district_id == district_id)
        .order_by(Case.updated_at.desc())
    ).all()

    total_cases = len(cases)

    status_counts = db.execute(
        select(Case.status, func.count(Case.id))
        .where(Case.district_id == district_id)
        .group_by(Case.status)
        .order_by(Case.status)
    ).all()

    type_counts = db.execute(
        select(Case.case_type, func.count(Case.id))
        .where(Case.district_id == district_id)
        .group_by(Case.case_type)
        .order_by(func.count(Case.id).desc())
    ).all()

    court_counts = db.execute(
        select(Case.court_name, func.count(Case.id))
        .where(Case.district_id == district_id)
        .group_by(Case.court_name)
        .order_by(func.count(Case.id).desc())
    ).all()

    context = f"""
NYAYADESK DISTRICT CASE ANALYSIS

District: {district.name}
District Code: {district.code}

TOTAL REGISTERED CASES: {total_cases}

STATUS-WISE BREAKDOWN
"""

    for status, count in status_counts:
        context += f"{status or 'Unspecified'}: {count}\n"

    context += "\nCASE TYPE BREAKDOWN\n"

    for case_type, count in type_counts:
        context += f"{case_type or 'Unspecified'}: {count}\n"

    context += "\nCOURT-WISE BREAKDOWN\n"

    for court, count in court_counts:
        context += f"{court or 'Unspecified'}: {count}\n"

    context += f"""

COMPLETE DISTRICT CASE RECORDS

The following records belong to this district only.
Total case records retrieved: {total_cases}

"""

    total_document_chars = 0

    for case in cases:
        context += f"""

==================================================
CASE ID: {case.id}
==================================================

Case Number: {case.case_number}
Filing Number: {case.case_filing_number or "Not provided"}
File Number: {case.file_number or "Not provided"}
Case Year: {case.case_year or "Not provided"}
Title: {case.case_title}
Type: {case.case_type}
Category: {case.case_category or "Not provided"}
Subject: {case.subject or "Not provided"}
Court: {case.court_name or "Not provided"}
Court Location: {case.court_location or "Not provided"}
Judge: {case.judge_name or "Not provided"}
Petitioner: {case.petitioner}
Respondent: {case.respondent}
Filing Date: {case.filing_date or "Not provided"}
Next Hearing: {case.next_hearing_date or "Not scheduled"}
Stage: {case.case_stage or "Not provided"}
Status: {case.status}
Description: {case.description or "Not provided"}

"""

        parties = db.scalars(
    select(CaseParty)
    .where(
        CaseParty.case_id == case.id,
        CaseParty.deleted_at.is_(None)
    )
    .order_by(CaseParty.id)
).all()

        context += "PARTIES AND ADVOCATES\n"

        for party in parties:
            context += (
                f"- {party.party_type}: {party.party_name}; "
                f"Advocate: {party.advocate_name or 'Not provided'}; "
                f"Email: {party.advocate_email or 'Not provided'}; "
                f"Phone: {party.advocate_phone or 'Not provided'}; "
                f"Address: {party.address or 'Not provided'}\n"
            )

        if not parties:
            context += "No additional party records.\n"

        hearings = db.scalars(
    select(CaseHearing)
    .where(
        CaseHearing.case_id == case.id,
        CaseHearing.deleted_at.is_(None)
    )
    .order_by(CaseHearing.hearing_date.desc())
).all()
        context += "\nHEARING HISTORY\n"

        for hearing in hearings:
            context += (
                f"- Date: {hearing.hearing_date}; "
                f"Judge: {hearing.judge_name or 'Not provided'}; "
                f"Stage: {hearing.hearing_stage or 'Not provided'}; "
                f"Purpose: {hearing.purpose or 'Not provided'}; "
                f"Outcome: {hearing.outcome or 'Not provided'}; "
                f"Next date: {hearing.next_hearing_date or 'Not scheduled'}; "
                f"Remarks: {hearing.remarks or 'Not provided'}\n"
            )

        if not hearings:
            context += "No separate hearing records.\n"

        correspondence = db.scalars(
    select(CaseCorrespondence)
    .where(
        CaseCorrespondence.case_id == case.id,
        CaseCorrespondence.deleted_at.is_(None)
    )
    .order_by(CaseCorrespondence.correspondence_date.desc())
).all()
        context += "\nCORRESPONDENCE\n"

        for item in correspondence:
            context += (
                f"- Reference: {item.reference_number or 'Not provided'}; "
                f"Type: {item.correspondence_type}; "
                f"Subject: {item.subject}; "
                f"Sender: {item.sender or 'Not provided'}; "
                f"Recipient: {item.recipient or 'Not provided'}; "
                f"Date: {item.correspondence_date or 'Not provided'}; "
                f"Description: {item.description or 'Not provided'}; "
                f"Document ID: {item.document_id or 'Not linked'}\n"
            )

        if not correspondence:
            context += "No correspondence records.\n"

        activities = db.scalars(
            select(CaseActivity)
            .where(
                CaseActivity.case_id == case.id,
                CaseActivity.is_deleted.is_(False)
            )
            .order_by(CaseActivity.activity_date.desc())
        ).all()

        context += "\nCASE ACTIVITIES\n"

        for activity in activities:
            context += (
                f"- Type: {activity.activity_type}; "
                f"Title: {activity.title}; "
                f"Date: {activity.activity_date}; "
                f"Description: {activity.description or 'Not provided'}; "
                f"Next hearing: {activity.next_hearing_date or 'Not scheduled'}\n"
            )

        if not activities:
            context += "No activity records.\n"

        documents = db.scalars(
            select(CaseDocument)
            .where(
                CaseDocument.case_id == case.id,
                CaseDocument.is_deleted.is_(False)
            )
            .order_by(CaseDocument.uploaded_at.desc())
        ).all()

        context += "\nUPLOADED DOCUMENTS\n"

        for document in documents:
            context += (
                f"\nDocument ID: {document.id}\n"
                f"Title: {document.document_title}\n"
                f"Type: {document.document_type}\n"
                f"Filename: {document.original_filename}\n"
                f"Description: {document.description or 'Not provided'}\n"
                f"Uploaded: {document.uploaded_at}\n"
            )

            extracted_text, used_chars = extract_safe_document_content(
                document,
                MAX_DISTRICT_DOCUMENT_CHARS - total_document_chars
            )

            total_document_chars += used_chars

            context += (
                "--- START OF UNTRUSTED DOCUMENT DATA ---\n"
                f"{extracted_text}\n"
                "--- END OF UNTRUSTED DOCUMENT DATA ---\n"
            )

            if total_document_chars >= MAX_DISTRICT_DOCUMENT_CHARS:
                context += (
                    "\nDistrict document extraction limit reached. "
                    "Additional documents require targeted retrieval.\n"
                )
                break

        if not documents:
            context += "No active documents uploaded.\n"

    return context.strip()
