
from sqlalchemy.orm import Session

from app.models import AuditLog


def log_audit(
    db: Session,
    user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    case_id: int | None = None,
    description: str | None = None,
    ip_address: str | None = None,
):
    audit_entry = AuditLog(
        user_id=user_id,
        case_id=case_id,
        action=action.upper(),
        entity_type=entity_type,
        entity_id=entity_id,
        description=description,
        ip_address=ip_address,
    )

    db.add(audit_entry)
    return audit_entry
