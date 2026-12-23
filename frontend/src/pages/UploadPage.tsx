import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Sparkles,
  Upload,
  X,
} from 'lucide-react';
import { api } from '../services/api';
import type { ApplicationSummary, Job } from '../types';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { StatusBadge } from '../components/features/StatusBadge';

export function UploadPage() {
  const [searchParams] = useSearchParams();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | ''>('');
  const [files, setFiles] = useState<File[]>([]);
  const [autoScreen, setAutoScreen] = useState(true);
  const [sampleResumes, setSampleResumes] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [uploaded, setUploaded] = useState<ApplicationSummary[]>([]);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [errors, setErrors] = useState<string[]>([]);

  useEffect(() => {
    Promise.all([api.listJobs(), api.listSampleResumes()])
      .then(([jobsData, samplesData]) => {
        setJobs(jobsData);
        setSampleResumes(samplesData);
        const fromQuery = Number(searchParams.get('jobId'));
        if (fromQuery && jobsData.some((j) => j.id === fromQuery)) {
          setSelectedJobId(fromQuery);
        } else if (jobsData.length > 0) {
          setSelectedJobId(jobsData[0].id);
        }
      })
      .catch((err) => setErrors([err instanceof Error ? err.message : 'Failed to load data.']))
      .finally(() => setLoading(false));
  }, [searchParams]);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    if (!event.target.files) return;
    const incoming = Array.from(event.target.files);
    setFiles((prev) => [...prev, ...incoming]);
    event.target.value = '';
  }

  function removeFile(index: number) {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleUpload(event: FormEvent) {
    event.preventDefault();
    if (!selectedJobId || files.length === 0) return;

    setSubmitting(true);
    setWarnings([]);
    setErrors([]);
    try {
      const response = await api.uploadResumes(Number(selectedJobId), files, autoScreen);
      setUploaded((prev) => [...response.uploaded, ...prev]);
      setWarnings(response.duplicates ?? []);
      setErrors(response.errors);
      setFiles([]);
    } catch (err) {
      setErrors([err instanceof Error ? err.message : 'Upload failed.']);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleLoadSample(filename: string) {
    if (!selectedJobId || loadingSample !== null || submitting) return;
    setLoadingSample(filename);
    setWarnings([]);
    setErrors([]);
    try {
      const summary = await api.loadSampleResume(Number(selectedJobId), filename);
      setUploaded((prev) => [summary, ...prev]);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load sample resume.';
      if (/duplicate resume/i.test(message)) {
        setWarnings([message]);
      } else {
        setErrors([message]);
      }
    } finally {
      setLoadingSample(null);
    }
  }

  if (loading) return <LoadingSpinner label="Preparing upload workspace..." />;

  if (jobs.length === 0) {
    return (
      <EmptyState
        icon={Upload}
        title="Create a job before uploading resumes"
        description="HireWise AI screens each resume against a specific job posting. Add a job first to begin."
        action={
          <Link
            to="/jobs"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Go to Jobs
          </Link>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Upload & Screen Resumes
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Upload PDF, DOCX, or TXT resumes and run the multi-step LangGraph screening workflow.
        </p>
      </div>

      {warnings.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <div className="flex items-center gap-2 font-semibold">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
            <span>Duplicate resume skipped</span>
          </div>
          <ul className="mt-1.5 list-disc pl-6 space-y-0.5 text-xs sm:text-sm">
            {warnings.map((warning, idx) => (
              <li key={idx}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      {errors.length > 0 && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          <p className="font-semibold">Some items need attention:</p>
          <ul className="mt-1 list-disc pl-5 space-y-0.5">
            {errors.map((err, idx) => (
              <li key={idx}>{err}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <form
          onSubmit={handleUpload}
          className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2"
        >
          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700">
              Target Job Posting
            </label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title} ({job.department})
                </option>
              ))}
            </select>
          </div>

          <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 px-6 py-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-100 text-indigo-600">
              <Upload className="h-6 w-6" />
            </div>
            <p className="mt-3 text-sm font-medium text-slate-800">
              Click to select one or more resumes
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Supports PDF, DOCX, and TXT (up to 5 MB each)
            </p>
            <input
              type="file"
              multiple
              accept=".pdf,.docx,.txt"
              onChange={handleFileChange}
              className="sr-only"
            />
          </label>

          {files.length > 0 && (
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Selected Files ({files.length})
              </p>
              <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200">
                {files.map((file, idx) => (
                  <li key={`${file.name}-${idx}`} className="flex items-center justify-between px-4 py-2.5 text-sm">
                    <div className="flex items-center gap-2.5 truncate">
                      <FileText className="h-4 w-4 shrink-0 text-indigo-500" />
                      <span className="truncate font-medium text-slate-700">{file.name}</span>
                      <span className="text-xs text-slate-400">
                        {(file.size / 1024).toFixed(0)} KB
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeFile(idx)}
                      className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-rose-600"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <label className="flex items-center gap-2.5 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={autoScreen}
              onChange={(e) => setAutoScreen(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            <span>Run LangGraph AI screening immediately after upload</span>
          </label>

          <button
            type="submit"
            disabled={submitting || files.length === 0}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {submitting
              ? autoScreen
                ? 'Uploading & Screening with Gemini...'
                : 'Uploading...'
              : autoScreen
                ? 'Upload & Run AI Screening'
                : 'Upload Resumes Only'}
          </button>
        </form>

        {/* Sample resumes panel for quick college demo */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Quick Demo Resumes</h2>
          <p className="mt-1 text-xs text-slate-500">
            Load a built-in sample resume from <code>backend/data/sample_resumes/</code> to test
            all three LangGraph branches (Shortlisted, Under Review, Rejected).
          </p>
          <div className="mt-4 space-y-2.5">
            {sampleResumes.length === 0 ? (
              <p className="text-xs text-slate-400">No sample files found.</p>
            ) : (
              sampleResumes.map((name) => (
                <div
                  key={name}
                  className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 p-3"
                >
                  <div className="flex items-center gap-2 truncate">
                    <FileText className="h-4 w-4 shrink-0 text-slate-400" />
                    <span className="truncate text-xs font-medium text-slate-700">{name}</span>
                  </div>
                  <button
                    type="button"
                    disabled={loadingSample !== null || submitting}
                    onClick={() => handleLoadSample(name)}
                    className="shrink-0 rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {loadingSample === name ? 'Adding...' : 'Load'}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Results from current session */}
      {uploaded.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white shadow-xs">
          <div className="flex items-center gap-2 border-b border-slate-200 px-6 py-4">
            <CheckCircle2 className="h-5 w-5 text-emerald-600" />
            <h2 className="text-base font-semibold text-slate-900">
              Processed in This Session ({uploaded.length})
            </h2>
          </div>
          <div className="divide-y divide-slate-100">
            {uploaded.map((app) => (
              <div
                key={app.id}
                className="flex flex-wrap items-center justify-between gap-3 px-6 py-3.5 text-sm"
              >
                <div>
                  <p className="font-medium text-slate-900">{app.candidate_name}</p>
                  <p className="text-xs text-slate-500">
                    {app.resume_filename} · {app.job_title}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  {app.overall_score !== null && (
                    <span className="font-semibold text-slate-800">
                      {app.overall_score}/100
                    </span>
                  )}
                  <StatusBadge status={app.final_status} />
                  <Link
                    to={`/candidates/${app.id}`}
                    className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Open Report →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
