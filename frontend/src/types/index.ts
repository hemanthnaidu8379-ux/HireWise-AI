export type CandidateStatus = 'Pending' | 'Shortlisted' | 'Under Review' | 'Rejected';

export interface HealthStatus {
  status: string;
  app: string;
  version: string;
  gemini_configured: boolean;
  model: string;
}

export interface Job {
  id: number;
  title: string;
  department: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  experience_level: string;
  shortlist_threshold: number;
  review_threshold: number;
  created_at: string;
  application_count: number;
  shortlisted_count: number;
}

export interface JobFormData {
  title: string;
  department: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  experience_level: string;
  shortlist_threshold: number;
  review_threshold: number;
}

export interface JobDescriptionAnalysis {
  core_skills: string[];
  preferred_skills: string[];
  key_responsibilities: string[];
  seniority_expectations: string;
  domain_summary: string;
}

export interface ScreeningResult {
  id: number;
  overall_score: number;
  skills_score: number;
  experience_score: number;
  matched_skills: string[];
  missing_skills: string[];
  transferable_skills: string[];
  match_summary: string;
  strengths: string[];
  concerns: string[];
  summary_reasoning: string;
  recommendation_rationale: string;
  next_steps: string[];
  jd_analysis: JobDescriptionAnalysis | null;
  interview_questions: string[];
  email_draft: string;
  screened_at: string;
}

export interface ApplicationSummary {
  id: number;
  job_id: number;
  job_title: string;
  candidate_id: number;
  candidate_name: string;
  candidate_email: string;
  resume_filename: string;
  ai_status: CandidateStatus;
  final_status: CandidateStatus;
  overall_score: number | null;
  matched_skills_count: number;
  missing_skills_count: number;
  applied_at: string;
  updated_at: string;
}

export interface CandidateDetailInfo {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  parsed_skills: string[];
  years_experience: number | null;
  education: string;
  experience_summary: string;
  resume_filename: string;
  raw_resume_text_preview: string;
  created_at: string;
}

export interface ApplicationDetail {
  id: number;
  job_id: number;
  job_title: string;
  job_department: string;
  job_experience_level: string;
  shortlist_threshold: number;
  review_threshold: number;
  ai_status: CandidateStatus;
  final_status: CandidateStatus;
  recruiter_notes: string;
  applied_at: string;
  updated_at: string;
  candidate: CandidateDetailInfo;
  screening_result: ScreeningResult | null;
}

export interface UploadResponse {
  uploaded: ApplicationSummary[];
  duplicates?: string[];
  errors: string[];
}

export interface BatchScreeningResponse {
  job_id: number;
  screened: number;
  failed: { application_id: number; error: string }[];
}

export interface ScoreBucket {
  range: string;
  count: number;
}

export interface DashboardStats {
  total_jobs: number;
  total_candidates: number;
  total_applications: number;
  shortlisted_count: number;
  under_review_count: number;
  rejected_count: number;
  pending_count: number;
  average_score: number;
  recent_screenings: ApplicationSummary[];
  score_distribution: ScoreBucket[];
}
