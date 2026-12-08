
from datetime import date, datetime, timezone

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    # District relationship
    district_id: Mapped[int | None] = mapped_column(
        ForeignKey("districts.id", ondelete="RESTRICT"),
        nullable=True,
        index=True
    )

    district = relationship(
        "District",
        back_populates="cases"
    )

    # Basic case information
    case_number: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )

    case_title: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    case_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    case_category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    case_filing_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    file_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    case_year: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    subject: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Court information
    court_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    court_location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    judge_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # Legacy party fields - retained for compatibility
    petitioner: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    respondent: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Case dates
    filing_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    next_hearing_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True
    )

    # Case stage and status
    case_stage: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Pending",
        nullable=False,
        index=True
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Record timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Existing relationships
    documents = relationship(
        "CaseDocument",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    activities = relationship(
        "CaseActivity",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    # New case detail relationships
    parties = relationship(
        "CaseParty",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    hearings = relationship(
        "CaseHearing",
        back_populates="case",
        cascade="all, delete-orphan"
    )

    correspondence = relationship(
        "CaseCorrespondence",
        back_populates="case",
        cascade="all, delete-orphan"
    )
