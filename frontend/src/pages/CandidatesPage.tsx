import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Search, Sparkles, Trash2, Users } from 'lucide-react';
import { api } from '../services/api';
import type { ApplicationSummary, Job } from '../types';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ScoreBar } from '../components/features/ScoreBar';
import { StatusBadge } from '../components/features/StatusBadge';
import { formatDate } from '../utils/formatters';

export function CandidatesPage() {
  const [searchParams] = useSearchParams();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [candidates, setCandidates] = useState<ApplicationSummary[]>([]);
  const [jobFilter, setJobFilter] = useState<string>(searchParams.get('jobId') ?? '');
  const [statusFilter, setStatusFilter] = useState('All');
  const [sortBy, setSortBy] = useState('score_desc');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [screeningId, setScreeningId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadCandidates = useCallback(async () => {
    setError(null);
    try {
      const data = await api.listCandidates({
        jobId: jobFilter ? Number(jobFilter) : null,
        status: statusFilter,
        search,
        sortBy,
      });
      setCandidates(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load candidates.');
    } finally {
      setLoading(false);
    }
  }, [jobFilter, statusFilter, search, sortBy]);

  useEffect(() => {
    api.listJobs().then(setJobs).catch(() => {});
  }, []);

  useEffect(() => {
    loadCandidates();
  }, [loadCandidates]);

  async function handleRunScreen(id: number) {
    setScreeningId(id);
    setError(null);
    try {
      await api.runScreening(id);
      await loadCandidates();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI screening failed.');
    } finally {
      setScreeningId(null);
    }
  }

  async function handleDelete(app: ApplicationSummary) {
    if (!window.confirm(`Remove "${app.candidate_name}" from "${app.job_title}"?`)) return;
    try {
      await api.deleteApplication(app.id);
      await loadCandidates();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Candidates</h1>
          <p className="mt-1 text-sm text-slate-500">
            Filter, rank, and review every candidate evaluated by HireWise AI.
          </p>
        </div>
        <Link
          to="/upload"
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700"
        >
          Upload More Resumes
        </Link>
      </div>

      {/* Filters toolbar */}
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search name, email, role..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
        <select
          value={jobFilter}
          onChange={(e) => setJobFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Jobs</option>
          {jobs.map((job) => (
            <option key={job.id} value={String(job.id)}>
              {job.title}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="All">All Statuses</option>
          <option value="Shortlisted">Shortlisted</option>
          <option value="Under Review">Under Review</option>
          <option value="Rejected">Rejected</option>
          <option value="Pending">Pending</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="score_desc">Highest Score First</option>
          <option value="score_asc">Lowest Score First</option>
          <option value="newest">Newest First</option>
        </select>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading candidates..." />
      ) : candidates.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No matching candidates"
          description="Try clearing your filters or upload resumes to start screening candidates."
        />
      ) : (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Candidate</th>
                  <th className="px-5 py-3.5">Role</th>
                  <th className="w-44 px-5 py-3.5">AI Score</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Skills Match</th>
                  <th className="px-5 py-3.5">Applied</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {candidates.map((app) => (
                  <tr key={app.id} className="hover:bg-slate-50/80">
                    <td className="px-5 py-3.5">
                      <Link
                        to={`/candidates/${app.id}`}
                        className="font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {app.candidate_name}
                      </Link>
                      <p className="text-xs text-slate-500">
                        {app.candidate_email || app.resume_filename}
                      </p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-600">{app.job_title}</td>
                    <td className="px-5 py-3.5">
                      <ScoreBar score={app.overall_score} />
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={app.final_status} />
                      {app.final_status !== app.ai_status && (
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          AI: {app.ai_status}
                        </p>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      {app.overall_score !== null ? (
                        <>
                          <span className="font-medium text-emerald-700">
                            {app.matched_skills_count} matched
                          </span>
                          <span className="mx-1 text-slate-300">·</span>
                          <span className="text-rose-600">{app.missing_skills_count} missing</span>
                        </>
                      ) : (
                        <span className="text-slate-400">Not screened</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-500">
                      {formatDate(app.applied_at)}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          type="button"
                          disabled={screeningId === app.id}
                          onClick={() => handleRunScreen(app.id)}
                          title="Run LangGraph screening"
                          className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          {screeningId === app.id ? '...' : app.overall_score === null ? 'Screen' : 'Re-run'}
                        </button>
                        <Link
                          to={`/candidates/${app.id}`}
                          className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          Report
                        </Link>
                        <button
                          type="button"
                          onClick={() => handleDelete(app)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          title="Delete application"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
