"""SQLAlchemy ORM models representing the HireWise AI SQLite schema."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Job(Base):
    """A job opening created by a recruiter."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[str] = mapped_column(String(120), default="Engineering", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    # Stored as JSON-encoded string arrays for SQLite simplicity
    required_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    nice_to_have_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(80), default="Entry Level (0-2 yrs)", nullable=False)
    shortlist_threshold: Mapped[int] = mapped_column(Integer, default=75, nullable=False)
    review_threshold: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )


class Candidate(Base):
    """A candidate profile extracted from an uploaded resume."""

    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), default="Pending Extraction", nullable=False)
    email: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    parsed_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    years_experience: Mapped[float | None] = mapped_column(Float, nullable=True)
    education: Mapped[str] = mapped_column(Text, default="", nullable=False)
    experience_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    resume_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_path: Mapped[str] = mapped_column(String(500), nullable=False)
    resume_hash: Mapped[str] = mapped_column(String(64), default="", index=True, nullable=False)
    raw_resume_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="candidate", cascade="all, delete-orphan"
    )


class Application(Base):
    """Links a candidate to a job and tracks AI vs. human recruiter decisions."""

    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("job_id", "candidate_id", name="uq_job_candidate"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)

    # Status values: Pending | Shortlisted | Under Review | Rejected
    ai_status: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False)
    final_status: Mapped[str] = mapped_column(String(40), default="Pending", nullable=False)
    recruiter_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    job: Mapped["Job"] = relationship("Job", back_populates="applications")
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="applications")
    screening_result: Mapped["ScreeningResult | None"] = relationship(
        "ScreeningResult",
        back_populates="application",
        uselist=False,
        cascade="all, delete-orphan",
    )


class ScreeningResult(Base):
    """Output produced by the LangGraph AI screening pipeline."""

    __tablename__ = "screening_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )

    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    skills_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)

    matched_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    missing_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    transferable_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    match_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    strengths: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    concerns: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    summary_reasoning: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recommendation_rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    next_steps: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    jd_analysis: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    interview_questions: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    email_draft: Mapped[str] = mapped_column(Text, default="", nullable=False)

    screened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    application: Mapped["Application"] = relationship("Application", back_populates="screening_result")
