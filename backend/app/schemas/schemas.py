"""Pydantic schemas for API requests, responses, and structured Gemini outputs."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

CandidateStatus = Literal["Pending", "Shortlisted", "Under Review", "Rejected"]


# ---------------------------------------------------------------------------
# Job schemas
# ---------------------------------------------------------------------------


class JobBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    department: str = Field(default="Engineering", min_length=1, max_length=120)
    description: str = Field(..., min_length=10)
    required_skills: List[str] = Field(default_factory=list)
    nice_to_have_skills: List[str] = Field(default_factory=list)
    experience_level: str = Field(default="Entry Level (0-2 yrs)", max_length=80)
    shortlist_threshold: int = Field(default=75, ge=1, le=100)
    review_threshold: int = Field(default=50, ge=0, le=99)

    @model_validator(mode="after")
    def validate_thresholds(self) -> "JobBase":
        if self.review_threshold >= self.shortlist_threshold:
            raise ValueError("review_threshold must be lower than shortlist_threshold.")
        return self


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    department: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, min_length=10)
    required_skills: Optional[List[str]] = None
    nice_to_have_skills: Optional[List[str]] = None
    experience_level: Optional[str] = Field(default=None, max_length=80)
    shortlist_threshold: Optional[int] = Field(default=None, ge=1, le=100)
    review_threshold: Optional[int] = Field(default=None, ge=0, le=99)


class JobResponse(JobBase):
    id: int
    created_at: datetime
    application_count: int = 0
    shortlisted_count: int = 0


# ---------------------------------------------------------------------------
# Structured AI output schemas (enforced by LangChain + Gemini)
# ---------------------------------------------------------------------------


class ParsedResumeProfile(BaseModel):
    """Structured candidate details extracted from resume text."""

    full_name: str = Field(description="Candidate's full name, or 'Unknown Candidate' if missing.")
    email: str = Field(default="", description="Candidate's email address if found, else empty string.")
    phone: str = Field(default="", description="Candidate's phone number if found, else empty string.")
    skills: List[str] = Field(
        default_factory=list,
        description="Technical and soft skills mentioned in the resume (concise terms).",
    )
    years_experience: float = Field(
        default=0.0,
        ge=0,
        description="Estimated total years of relevant experience (0 if fresher/student).",
    )
    education: str = Field(
        default="",
        description="Highest degree, branch, and institution/year in one concise line.",
    )
    experience_summary: str = Field(
        default="",
        description="Concise 2-3 sentence summary of relevant roles, internships, and projects.",
    )


class JobDescriptionAnalysis(BaseModel):
    """Structured analysis of a job posting produced by the JD Analyzer Agent."""

    core_skills: List[str] = Field(
        default_factory=list,
        description="Essential must-have technical and domain skills required for success in the role.",
    )
    preferred_skills: List[str] = Field(
        default_factory=list,
        description="Helpful bonus or nice-to-have skills mentioned or implied by the job description.",
    )
    key_responsibilities: List[str] = Field(
        default_factory=list,
        description="3-6 concise core responsibilities inferred from the job description.",
    )
    seniority_expectations: str = Field(
        default="",
        description="Concise summary of expected experience level, autonomy, and project ownership.",
    )
    domain_summary: str = Field(
        default="",
        description="One-sentence summary of the role focus and team domain.",
    )


class CandidateMatchReport(BaseModel):
    """Structured comparison between parsed candidate profile and analyzed job description."""

    skills_score: float = Field(ge=0, le=100, description="Skill alignment score from 0 to 100.")
    experience_score: float = Field(
        ge=0,
        le=100,
        description="Experience and project relevance score from 0 to 100.",
    )
    matched_skills: List[str] = Field(
        default_factory=list,
        description="Core or preferred job skills demonstrated in the candidate's resume.",
    )
    missing_skills: List[str] = Field(
        default_factory=list,
        description="Important core job skills missing from the candidate's resume.",
    )
    transferable_skills: List[str] = Field(
        default_factory=list,
        description="Adjacent skills from the candidate that transfer well to this role.",
    )
    match_summary: str = Field(
        description="Objective 2-4 sentence comparison of candidate fit vs. analyzed job criteria."
    )


class CandidateEvaluationReport(BaseModel):
    """Holistic candidate evaluation built on top of the match report."""

    overall_score: float = Field(ge=0, le=100, description="Overall job fit score from 0 to 100.")
    strengths: List[str] = Field(
        default_factory=list,
        description="2-4 concrete, job-relevant strengths backed by resume evidence.",
    )
    concerns: List[str] = Field(
        default_factory=list,
        description="1-3 objective skill/experience gaps or risks to clarify.",
    )
    summary_reasoning: str = Field(
        description="Clear, fair, evidence-based 3-5 sentence explanation of the overall score."
    )


class RecruitmentRecommendation(BaseModel):
    """Final action plan, interview/clarification questions, and email draft from Agent 5."""

    recommendation_rationale: str = Field(
        description="Concise 2-3 sentence rationale explaining the recommended hiring action."
    )
    next_steps: List[str] = Field(
        default_factory=list,
        description="2-4 concrete recommended next steps for the recruiter.",
    )
    questions: List[str] = Field(
        default_factory=list,
        description="5 tailored interview questions (Shortlisted), 3 clarification questions (Under Review), or empty list (Rejected).",
    )
    email_subject: str = Field(description="Professional email subject line.")
    email_body: str = Field(description="Polite, personalized email body ready for recruiter review.")


class CandidateEvaluation(BaseModel):
    """Structured fit evaluation comparing a candidate profile against a job description."""

    overall_score: float = Field(ge=0, le=100, description="Overall job fit score from 0 to 100.")
    skills_score: float = Field(ge=0, le=100, description="Skill alignment score from 0 to 100.")
    experience_score: float = Field(ge=0, le=100, description="Experience & project readiness score from 0 to 100.")
    matched_skills: List[str] = Field(default_factory=list, description="Required or relevant skills found.")
    missing_skills: List[str] = Field(default_factory=list, description="Important JD skills missing from resume.")
    summary_reasoning: str = Field(
        description="Clear, objective 3-5 sentence explanation of why the candidate received this score."
    )


class InterviewAndEmailOutput(BaseModel):
    """Tailored next-step questions and draft email generated by Gemini."""

    questions: List[str] = Field(
        default_factory=list,
        description="3-6 tailored interview or clarification questions based on the role and resume.",
    )
    email_subject: str = Field(description="Professional email subject line.")
    email_body: str = Field(description="Polite, personalized email body ready for recruiter review.")


# ---------------------------------------------------------------------------
# Candidate / Application / Screening response schemas
# ---------------------------------------------------------------------------


class ScreeningResultResponse(BaseModel):
    id: int
    overall_score: float
    skills_score: float
    experience_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    transferable_skills: List[str] = Field(default_factory=list)
    match_summary: str = ""
    strengths: List[str] = Field(default_factory=list)
    concerns: List[str] = Field(default_factory=list)
    summary_reasoning: str
    recommendation_rationale: str = ""
    next_steps: List[str] = Field(default_factory=list)
    jd_analysis: Optional[JobDescriptionAnalysis] = None
    interview_questions: List[str]
    email_draft: str
    screened_at: datetime


class ApplicationSummary(BaseModel):
    id: int
    job_id: int
    job_title: str
    candidate_id: int
    candidate_name: str
    candidate_email: str
    resume_filename: str
    ai_status: str
    final_status: str
    overall_score: Optional[float] = None
    matched_skills_count: int = 0
    missing_skills_count: int = 0
    applied_at: datetime
    updated_at: datetime


class CandidateDetailInfo(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    parsed_skills: List[str]
    years_experience: Optional[float] = None
    education: str
    experience_summary: str = ""
    resume_filename: str
    raw_resume_text_preview: str
    created_at: datetime


class ApplicationDetail(BaseModel):
    id: int
    job_id: int
    job_title: str
    job_department: str
    job_experience_level: str
    shortlist_threshold: int
    review_threshold: int
    ai_status: str
    final_status: str
    recruiter_notes: str
    applied_at: datetime
    updated_at: datetime
    candidate: CandidateDetailInfo
    screening_result: Optional[ScreeningResultResponse] = None


class RecruiterReviewUpdate(BaseModel):
    final_status: Optional[CandidateStatus] = None
    recruiter_notes: Optional[str] = Field(default=None, max_length=4000)


class UploadResponse(BaseModel):
    uploaded: List[ApplicationSummary]
    duplicates: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class LoadSampleRequest(BaseModel):
    job_id: int
    filename: str


class BatchScreeningFailure(BaseModel):
    application_id: int
    error: str


class BatchScreeningResponse(BaseModel):
    job_id: int
    screened: int
    failed: List[BatchScreeningFailure] = Field(default_factory=list)


class ScoreBucket(BaseModel):
    range: str
    count: int


class DashboardStats(BaseModel):
    total_jobs: int
    total_candidates: int
    total_applications: int
    shortlisted_count: int
    under_review_count: int
    rejected_count: int
    pending_count: int
    average_score: float
    recent_screenings: List[ApplicationSummary]
    score_distribution: List[ScoreBucket]
