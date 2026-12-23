import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRightLeft,
  Briefcase,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  GraduationCap,
  ListChecks,
  Mail,
  MessageSquare,
  Phone,
  Sparkles,
  ThumbsUp,
  XCircle,
} from 'lucide-react';
import { api } from '../services/api';
import type { ApplicationDetail, CandidateStatus } from '../types';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ScoreBar } from '../components/features/ScoreBar';
import { StatusBadge } from '../components/features/StatusBadge';
import { formatDate } from '../utils/formatters';

export function CandidateDetailPage() {
  const { id } = useParams<{ id: string }>();
  const applicationId = Number(id);

  const [detail, setDetail] = useState<ApplicationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [screening, setScreening] = useState(false);
  const [savingReview, setSavingReview] = useState(false);
  const [finalStatus, setFinalStatus] = useState<CandidateStatus>('Pending');
  const [notes, setNotes] = useState('');
  const [emailText, setEmailText] = useState('');
  const [copied, setCopied] = useState(false);
  const [showRawText, setShowRawText] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!applicationId) return;
    setLoading(true);
    api
      .getCandidateDetail(applicationId)
      .then((data) => {
        setDetail(data);
        setFinalStatus(data.final_status);
        setNotes(data.recruiter_notes);
        setEmailText(data.screening_result?.email_draft ?? '');
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load candidate.'))
      .finally(() => setLoading(false));
  }, [applicationId]);

  async function handleRunScreening() {
    setScreening(true);
    setError(null);
    setBanner(null);
    try {
      const updated = await api.runScreening(applicationId);
      setDetail(updated);
      setFinalStatus(updated.final_status);
      setEmailText(updated.screening_result?.email_draft ?? '');
      setBanner('LangGraph AI screening completed and saved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI screening failed.');
    } finally {
      setScreening(false);
    }
  }

  async function handleSaveReview() {
    setSavingReview(true);
    setError(null);
    setBanner(null);
    try {
      const updated = await api.updateReview(applicationId, {
        final_status: finalStatus,
        recruiter_notes: notes,
      });
      setDetail(updated);
      setBanner('Recruiter decision and notes saved.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save review.');
    } finally {
      setSavingReview(false);
    }
  }

  async function handleCopyEmail() {
    try {
      await navigator.clipboard.writeText(emailText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError('Could not copy automatically — please select and copy the email text.');
    }
  }

  if (loading) return <LoadingSpinner label="Loading candidate report..." />;
  if (!detail) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        {error ?? 'Candidate application not found.'}
      </div>
    );
  }

  const { candidate, screening_result: result } = detail;

  return (
    <div className="space-y-6">
      <Link
        to="/candidates"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Candidates
      </Link>

      {/* Header card */}
      <div className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              {candidate.full_name}
            </h1>
            <StatusBadge status={detail.final_status} />
          </div>
          <p className="mt-1 text-sm text-slate-600">
            Applied for <strong className="text-slate-800">{detail.job_title}</strong> ({detail.job_department}) ·{' '}
            {formatDate(detail.applied_at)}
          </p>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-slate-500">
            {candidate.email && (
              <span className="inline-flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5" /> {candidate.email}
              </span>
            )}
            {candidate.phone && (
              <span className="inline-flex items-center gap-1.5">
                <Phone className="h-3.5 w-3.5" /> {candidate.phone}
              </span>
            )}
            {candidate.education && (
              <span className="inline-flex items-center gap-1.5">
                <GraduationCap className="h-3.5 w-3.5" /> {candidate.education}
              </span>
            )}
            <span className="inline-flex items-center gap-2">
              <a
                href={api.getResumeUrl(detail.id, false)}
                target="_blank"
                rel="noopener noreferrer"
                title="Open resume in a new tab"
                className="inline-flex items-center gap-1.5 text-indigo-600 hover:text-indigo-700 hover:underline"
              >
                <FileText className="h-3.5 w-3.5" />
                {candidate.resume_filename}
              </a>
              <a
                href={api.getResumeUrl(detail.id, true)}
                download={candidate.resume_filename}
                title="Download original resume"
                aria-label="Download original resume"
                className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[11px] font-medium text-slate-600 hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700"
              >
                <Download className="h-3 w-3" />
                Download
              </a>
            </span>
          </div>
        </div>

        <button
          type="button"
          disabled={screening}
          onClick={handleRunScreening}
          className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
        >
          <Sparkles className="h-4 w-4" />
          {screening
            ? 'Running LangGraph Pipeline...'
            : result
              ? 'Re-run AI Screening'
              : 'Run AI Screening'}
        </button>
      </div>

      {banner && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {banner}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {!result ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <Sparkles className="mx-auto h-10 w-10 text-indigo-400" />
          <h2 className="mt-3 text-base font-semibold text-slate-900">Not screened yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Click <strong>Run AI Screening</strong> above to execute the Gemini + LangGraph
            workflow (Parse → Evaluate → Route → Interview Kit & Email Draft).
          </p>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Left 2 columns: AI evaluation */}
          <div className="space-y-6 lg:col-span-2">
            {/* AI Recommendation & Scoring */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2.5">
                  <h2 className="text-base font-semibold text-slate-900">
                    AI Recommendation & Scoring
                  </h2>
                  <StatusBadge status={detail.ai_status} />
                </div>
                <span className="text-xs text-slate-500">
                  Cutoffs: Shortlist ≥ {detail.shortlist_threshold} · Review ≥{' '}
                  {detail.review_threshold}
                </span>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-3">
                <div className="rounded-xl bg-slate-50 p-4">
                  <ScoreBar score={result.overall_score} label="Overall Fit" />
                </div>
                <div className="rounded-xl bg-slate-50 p-4">
                  <ScoreBar score={result.skills_score} label="Skills Match" />
                </div>
                <div className="rounded-xl bg-slate-50 p-4">
                  <ScoreBar score={result.experience_score} label="Experience" />
                </div>
              </div>

              {result.recommendation_rationale && (
                <div className="mt-5 rounded-xl border border-indigo-100 bg-indigo-50/50 p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-700">
                    Recommendation Rationale
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-800">
                    {result.recommendation_rationale}
                  </p>
                </div>
              )}

              <div className="mt-5 grid gap-4 sm:grid-cols-1">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Evaluation Summary
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-700">
                    {result.summary_reasoning}
                  </p>
                </div>

                {result.match_summary && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Matching Summary
                    </h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-700">
                      {result.match_summary}
                    </p>
                  </div>
                )}
              </div>

              {!result.jd_analysis &&
                result.strengths.length === 0 &&
                result.concerns.length === 0 &&
                result.next_steps.length === 0 && (
                  <p className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                    This candidate was screened before the 5-agent report upgrade. Click{' '}
                    <strong>Re-run AI Screening</strong> above to populate Job Description Analysis,
                    Strengths & Concerns, Transferable Skills, and Next-Step Recommendations.
                  </p>
                )}
            </div>

            {/* Matched, Missing & Transferable Skills */}
            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center gap-2 text-emerald-700">
                  <CheckCircle2 className="h-4 w-4" />
                  <h2 className="text-sm font-semibold">
                    Matched ({result.matched_skills.length})
                  </h2>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {result.matched_skills.length > 0 ? (
                    result.matched_skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-600/20"
                      >
                        {skill}
                      </span>
                    ))
                  ) : (
                    <p className="text-xs text-slate-400">No direct matches detected.</p>
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center gap-2 text-rose-700">
                  <XCircle className="h-4 w-4" />
                  <h2 className="text-sm font-semibold">
                    Missing ({result.missing_skills.length})
                  </h2>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {result.missing_skills.length > 0 ? (
                    result.missing_skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 ring-1 ring-inset ring-rose-600/20"
                      >
                        {skill}
                      </span>
                    ))
                  ) : (
                    <p className="text-xs text-slate-400">No major skill gaps identified.</p>
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex items-center gap-2 text-sky-700">
                  <ArrowRightLeft className="h-4 w-4" />
                  <h2 className="text-sm font-semibold">
                    Transferable ({result.transferable_skills.length})
                  </h2>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {result.transferable_skills.length > 0 ? (
                    result.transferable_skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-700 ring-1 ring-inset ring-sky-600/20"
                      >
                        {skill}
                      </span>
                    ))
                  ) : (
                    <p className="text-xs text-slate-400">No transferable skills listed.</p>
                  )}
                </div>
              </div>
            </div>

            {/* Strengths & Concerns */}
            {(result.strengths.length > 0 || result.concerns.length > 0) && (
              <div className="grid gap-6 sm:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                  <div className="flex items-center gap-2 text-emerald-700">
                    <ThumbsUp className="h-4 w-4" />
                    <h2 className="text-sm font-semibold">Candidate Strengths</h2>
                  </div>
                  {result.strengths.length > 0 ? (
                    <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
                      {result.strengths.map((item, idx) => (
                        <li key={idx} className="leading-relaxed">
                          {item}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-3 text-xs text-slate-400">No strengths recorded.</p>
                  )}
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                  <div className="flex items-center gap-2 text-amber-700">
                    <AlertTriangle className="h-4 w-4" />
                    <h2 className="text-sm font-semibold">Concerns & Gaps</h2>
                  </div>
                  {result.concerns.length > 0 ? (
                    <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-700">
                      {result.concerns.map((item, idx) => (
                        <li key={idx} className="leading-relaxed">
                          {item}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-3 text-xs text-slate-400">No major concerns flagged.</p>
                  )}
                </div>
              </div>
            )}

            {/* Next-Step Recommendations */}
            {result.next_steps.length > 0 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                <div className="flex items-center gap-2 text-indigo-700">
                  <ListChecks className="h-4 w-4" />
                  <h2 className="text-base font-semibold text-slate-900">
                    Next-Step Recommendations
                  </h2>
                </div>
                <ul className="mt-3 space-y-2 text-sm text-slate-700">
                  {result.next_steps.map((step, idx) => (
                    <li key={idx} className="flex items-start gap-2.5">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
                      <span className="leading-relaxed">{step}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Job Description Analysis */}
            {result.jd_analysis && (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                <div className="flex items-center gap-2 text-indigo-700">
                  <Briefcase className="h-4 w-4" />
                  <h2 className="text-base font-semibold text-slate-900">
                    Job Description Analysis
                  </h2>
                </div>

                {result.jd_analysis.domain_summary && (
                  <p className="mt-2.5 text-sm text-slate-700">
                    {result.jd_analysis.domain_summary}
                  </p>
                )}

                {result.jd_analysis.seniority_expectations && (
                  <p className="mt-2 text-xs text-slate-600">
                    <span className="font-semibold text-slate-700">Seniority Expectations:</span>{' '}
                    {result.jd_analysis.seniority_expectations}
                  </p>
                )}

                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Core Skills ({result.jd_analysis.core_skills.length})
                    </h3>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {result.jd_analysis.core_skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 ring-1 ring-inset ring-indigo-600/20"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Preferred Skills ({result.jd_analysis.preferred_skills.length})
                    </h3>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {result.jd_analysis.preferred_skills.length > 0 ? (
                        result.jd_analysis.preferred_skills.map((skill) => (
                          <span
                            key={skill}
                            className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700"
                          >
                            {skill}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">None listed</span>
                      )}
                    </div>
                  </div>
                </div>

                {result.jd_analysis.key_responsibilities.length > 0 && (
                  <div className="mt-4">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Key Responsibilities
                    </h3>
                    <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                      {result.jd_analysis.key_responsibilities.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* Interview / Clarification questions */}
            {result.interview_questions.length > 0 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
                <div className="flex items-center gap-2 text-indigo-700">
                  <MessageSquare className="h-4 w-4" />
                  <h2 className="text-base font-semibold text-slate-900">
                    {detail.ai_status === 'Shortlisted'
                      ? 'Tailored Interview Questions'
                      : 'Clarification Questions'}
                  </h2>
                </div>
                <ol className="mt-4 list-decimal space-y-2.5 pl-5 text-sm text-slate-700">
                  {result.interview_questions.map((question, idx) => (
                    <li key={idx} className="leading-relaxed">
                      {question}
                    </li>
                  ))}
                </ol>
              </div>
            )}

            {/* Editable Email Draft */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Mail className="h-4 w-4 text-indigo-600" />
                  <h2 className="text-base font-semibold text-slate-900">AI Drafted Email</h2>
                </div>
                <button
                  type="button"
                  onClick={handleCopyEmail}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  {copied ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-600" /> Copied!
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" /> Copy Email
                    </>
                  )}
                </button>
              </div>
              <textarea
                rows={9}
                value={emailText}
                onChange={(e) => setEmailText(e.target.value)}
                className="mt-3 w-full rounded-xl border border-slate-300 bg-slate-50 p-3.5 font-mono text-xs leading-relaxed text-slate-800 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
              <p className="mt-2 text-xs text-slate-400">
                Review and personalize this draft before sending from your email client.
              </p>
            </div>
          </div>

          {/* Right column: Human-in-the-loop review + Candidate profile */}
          <div className="space-y-6">
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">
                Recruiter Decision (Human-in-the-Loop)
              </h2>
              <p className="mt-1 text-xs text-slate-600">
                You always have the final say. Override the AI status or add interview notes below.
              </p>

              <div className="mt-4 space-y-4">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Final Status
                  </label>
                  <select
                    value={finalStatus}
                    onChange={(e) => setFinalStatus(e.target.value as CandidateStatus)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="Shortlisted">Shortlisted</option>
                    <option value="Under Review">Under Review</option>
                    <option value="Rejected">Rejected</option>
                    <option value="Pending">Pending</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Recruiter Notes
                  </label>
                  <textarea
                    rows={4}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Add feedback from phone screen or portfolio review..."
                    className="w-full rounded-lg border border-slate-300 bg-white p-3 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                  />
                </div>

                <button
                  type="button"
                  disabled={savingReview}
                  onClick={handleSaveReview}
                  className="w-full rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
                >
                  {savingReview ? 'Saving...' : 'Save Decision'}
                </button>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">Extracted Profile</h2>
              <dl className="mt-3 space-y-2.5 text-sm">
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Experience</dt>
                  <dd className="font-medium text-slate-800">
                    {candidate.years_experience !== null
                      ? `${candidate.years_experience} yrs`
                      : '—'}
                  </dd>
                </div>
                {candidate.experience_summary && (
                  <div>
                    <dt className="text-slate-500">Summary</dt>
                    <dd className="mt-1 text-xs leading-relaxed text-slate-700">
                      {candidate.experience_summary}
                    </dd>
                  </div>
                )}
                <div>
                  <dt className="text-slate-500">All Detected Skills</dt>
                  <dd className="mt-2 flex flex-wrap gap-1.5">
                    {candidate.parsed_skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700"
                      >
                        {skill}
                      </span>
                    ))}
                  </dd>
                </div>
              </dl>
            </div>
          </div>
        </div>
      )}

      {/* Collapsible raw resume preview */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-xs">
        <button
          type="button"
          onClick={() => setShowRawText((prev) => !prev)}
          className="flex w-full items-center justify-between px-6 py-4 text-left text-sm font-semibold text-slate-800 hover:bg-slate-50"
        >
          <span>Extracted Resume Text Preview</span>
          <span className="text-xs font-medium text-indigo-600">
            {showRawText ? 'Hide' : 'Show'}
          </span>
        </button>
        {showRawText && (
          <pre className="max-h-96 overflow-auto border-t border-slate-200 bg-slate-50 p-6 font-mono text-xs leading-relaxed text-slate-700 whitespace-pre-wrap">
            {candidate.raw_resume_text_preview}
          </pre>
        )}
      </div>
    </div>
  );
}
