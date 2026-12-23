import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Briefcase,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../services/api';
import type { Job, JobFormData } from '../types';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { JobFormModal } from '../components/features/JobFormModal';

export function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingJob, setEditingJob] = useState<Job | null>(null);
  const [screeningJobId, setScreeningJobId] = useState<number | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  async function loadJobs() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listJobs();
      setJobs(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load jobs.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadJobs();
  }, []);

  async function handleSaveJob(data: JobFormData) {
    if (editingJob) {
      await api.updateJob(editingJob.id, data);
      setBanner(`Updated "${data.title}".`);
    } else {
      await api.createJob(data);
      setBanner(`Created job "${data.title}".`);
    }
    await loadJobs();
  }

  async function handleDelete(job: Job) {
    if (!window.confirm(`Delete "${job.title}" and all its linked applications?`)) return;
    try {
      await api.deleteJob(job.id);
      setBanner(`Deleted "${job.title}".`);
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete job.');
    }
  }

  async function handleScreenPending(job: Job) {
    setScreeningJobId(job.id);
    setBanner(null);
    setError(null);
    try {
      const result = await api.runBatchScreening(job.id);
      const failureNote =
        result.failed.length > 0 ? ` (${result.failed.length} failed)` : '';
      setBanner(`Screened ${result.screened} pending candidate(s) for "${job.title}"${failureNote}.`);
      await loadJobs();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Batch screening failed.');
    } finally {
      setScreeningJobId(null);
    }
  }

  if (loading) return <LoadingSpinner label="Loading job postings..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Job Postings</h1>
          <p className="mt-1 text-sm text-slate-500">
            Define required skills, descriptions, and custom LangGraph routing thresholds.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditingJob(null);
            setModalOpen(true);
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          New Job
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

      {jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No job postings yet"
          description="Create a job role so HireWise AI can compare candidate resumes against its required skills and thresholds."
          action={
            <button
              type="button"
              onClick={() => {
                setEditingJob(null);
                setModalOpen(true);
              }}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
            >
              <Plus className="h-4 w-4" />
              Create First Job
            </button>
          }
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {jobs.map((job) => (
            <div
              key={job.id}
              className="flex flex-col rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition hover:border-slate-300"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="inline-flex items-center rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
                    {job.department}
                  </span>
                  <h2 className="mt-2 text-lg font-semibold text-slate-900">{job.title}</h2>
                  <p className="text-xs text-slate-500">{job.experience_level}</p>
                </div>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingJob(job);
                      setModalOpen(true);
                    }}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    title="Edit job"
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(job)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title="Delete job"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <p className="mt-3 line-clamp-2 text-sm text-slate-600">{job.description}</p>

              {job.required_skills.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {job.required_skills.slice(0, 8).map((skill) => (
                    <span
                      key={skill}
                      className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700"
                    >
                      {skill}
                    </span>
                  ))}
                  {job.required_skills.length > 8 && (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-500">
                      +{job.required_skills.length - 8}
                    </span>
                  )}
                </div>
              )}

              <div className="mt-4 flex items-center gap-4 border-t border-slate-100 pt-4 text-xs text-slate-500">
                <span>
                  <strong className="text-slate-800">{job.application_count}</strong> applicants
                </span>
                <span>
                  <strong className="text-emerald-600">{job.shortlisted_count}</strong> shortlisted
                </span>
                <span className="ml-auto">
                  Cutoffs: ≥{job.shortlist_threshold} / ≥{job.review_threshold}
                </span>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Link
                  to={`/upload?jobId=${job.id}`}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                >
                  <Upload className="h-3.5 w-3.5" />
                  Upload Resumes
                </Link>
                <button
                  type="button"
                  disabled={screeningJobId === job.id || job.application_count === 0}
                  onClick={() => handleScreenPending(job)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  {screeningJobId === job.id ? 'Screening...' : 'Screen Pending'}
                </button>
                <Link
                  to={`/candidates?jobId=${job.id}`}
                  className="ml-auto text-xs font-medium text-slate-600 hover:text-indigo-600"
                >
                  View candidates →
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {modalOpen && (
        <JobFormModal
          initialJob={editingJob}
          onClose={() => setModalOpen(false)}
          onSubmit={handleSaveJob}
        />
      )}
    </div>
  );
}
