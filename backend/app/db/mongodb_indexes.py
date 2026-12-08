
from app.db.mongodb import mongodb


def create_mongodb_indexes():
    """Create indexes required by NyayaDesk collections."""

    # Authentication
    mongodb.users.create_index("email", unique=True)
    mongodb.districts.create_index("code", unique=True)
    mongodb.districts.create_index("name", unique=True)
    mongodb.roles.create_index("name", unique=True)

    mongodb.user_roles.create_index(
        [("user_id", 1), ("role_id", 1)],
        unique=True
    )

    mongodb.user_district_assignments.create_index(
        [("user_id", 1), ("district_id", 1)],
        unique=True
    )

    # Cases
    mongodb.cases.create_index("case_number", unique=True)
    mongodb.cases.create_index("district_id")
    mongodb.cases.create_index("status")
    mongodb.cases.create_index("next_hearing_date")

    # Case details
    mongodb.case_parties.create_index("case_id")
    mongodb.case_parties.create_index("deleted_at")

    mongodb.case_hearings.create_index("case_id")
    mongodb.case_hearings.create_index("hearing_date")
    mongodb.case_hearings.create_index("deleted_at")

    mongodb.case_correspondence.create_index("case_id")
    mongodb.case_correspondence.create_index("document_id")
    mongodb.case_correspondence.create_index("deleted_at")

    mongodb.case_documents.create_index("case_id")
    mongodb.case_documents.create_index("is_deleted")

    mongodb.case_activities.create_index("case_id")
    mongodb.case_activities.create_index("next_hearing_date")

    # Audit
    mongodb.audit_logs.create_index("user_id")
    mongodb.audit_logs.create_index("case_id")
    mongodb.audit_logs.create_index("created_at")

    # AI Chat
    mongodb.chat_sessions.create_index("user_id")
    mongodb.chat_sessions.create_index("district_id")
    mongodb.chat_sessions.create_index("case_id")

    mongodb.chat_messages.create_index(
        [("session_id", 1), ("created_at", 1)]
    )

    print("NyayaDesk MongoDB indexes created successfully!")


def check_mongodb_collections():
    """Display existing collection names and document counts."""

    print("\nMongoDB Collection Status:")

    for collection_name in mongodb.list_collection_names():
        count = mongodb[collection_name].count_documents({})
        print(f"{collection_name}: {count} documents")

def create_legacy_id_indexes():
    """Prevent duplicate PostgreSQL legacy IDs in MongoDB."""

    collection_names = [
        "users",
        "roles",
        "districts",
        "user_roles",
        "user_district_assignments",
        "cases",
        "case_parties",
        "case_hearings",
        "case_correspondence",
        "case_documents",
        "case_activities",
        "audit_logs",
        "chat_sessions",
        "chat_messages",
    ]

    for name in collection_names:
        mongodb[name].create_index(
            "legacy_id",
            unique=True,
            name="unique_legacy_id"
        )

    print("Unique legacy_id indexes created successfully!")
