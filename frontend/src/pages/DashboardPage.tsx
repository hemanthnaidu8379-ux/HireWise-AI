import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Clock,
  FileSearch,
  Sparkles,
  TrendingUp,
  Upload,
  UserCheck,
  Users,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { DashboardStats } from '../types';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ScoreBar } from '../components/features/ScoreBar';
import { StatusBadge } from '../components/features/StatusBadge';
import { formatDate } from '../utils/formatters';

const SCORE_BAND_COLORS: Record<string, string> = {
  '0-24': '#f43f5e',
  '25-49': '#fb7185',
  '50-74': '#f59e0b',
  '75-100': '#10b981',
};

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function getPercent(part: number, total: number): number {
  if (total <= 0) return 0;
  return Math.round((part / total) * 100);
}

export function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboardStats()
      .then(setStats)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load dashboard.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading recruitment dashboard..." />;

  if (error) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        <p className="font-semibold">Unable to reach FastAPI backend</p>
        <p className="mt-1">{error}</p>
        <p className="mt-2 text-xs text-rose-600">
          Make sure the backend is running on <code>http://127.0.0.1:8000</code>.
        </p>
      </div>
    );
  }

  if (!stats) return null;

  const screenedCount = Math.max(0, stats.total_applications - stats.pending_count);
  const screenedPercent = getPercent(screenedCount, stats.total_applications);

  const summaryCards = [
    {
      label: 'Total Candidates',
      value: stats.total_candidates,
      sublabel: `${stats.total_applications} total application${stats.total_applications === 1 ? '' : 's'}`,
      badge: `${stats.total_jobs} open job${stats.total_jobs === 1 ? '' : 's'}`,
      icon: Users,
      accent: 'from-indigo-500 to-violet-600',
      iconBg: 'bg-indigo-50 text-indigo-600 ring-indigo-600/10',
      badgeClass: 'bg-indigo-50 text-indigo-700',
      to: '/candidates',
    },
    {
      label: 'Shortlisted',
      value: stats.shortlisted_count,
      sublabel: 'Ready for interview stage',
      badge: `${getPercent(stats.shortlisted_count, stats.total_applications)}%`,
      icon: CheckCircle2,
      accent: 'from-emerald-500 to-teal-500',
      iconBg: 'bg-emerald-50 text-emerald-600 ring-emerald-600/10',
      badgeClass: 'bg-emerald-50 text-emerald-700',
      to: '/candidates',
    },
    {
      label: 'Under Review',
      value: stats.under_review_count,
      sublabel: 'Awaiting recruiter decision',
      badge: `${getPercent(stats.under_review_count, stats.total_applications)}%`,
      icon: Clock,
      accent: 'from-amber-400 to-orange-500',
      iconBg: 'bg-amber-50 text-amber-600 ring-amber-600/10',
      badgeClass: 'bg-amber-50 text-amber-700',
      to: '/candidates',
    },
    {
      label: 'Rejected',
      value: stats.rejected_count,
      sublabel: 'Below job fit thresholds',
      badge: `${getPercent(stats.rejected_count, stats.total_applications)}%`,
      icon: XCircle,
      accent: 'from-rose-500 to-pink-600',
      iconBg: 'bg-rose-50 text-rose-600 ring-rose-600/10',
      badgeClass: 'bg-rose-50 text-rose-700',
      to: '/candidates',
    },
  ];

  const pipelineBreakdown = [
    {
      name: 'Shortlisted',
      value: stats.shortlisted_count,
      color: '#10b981',
      barClass: 'bg-emerald-500',
    },
    {
      name: 'Under Review',
      value: stats.under_review_count,
      color: '#f59e0b',
      barClass: 'bg-amber-500',
    },
    {
      name: 'Rejected',
      value: stats.rejected_count,
      color: '#f43f5e',
      barClass: 'bg-rose-500',
    },
    {
      name: 'Pending',
      value: stats.pending_count,
      color: '#94a3b8',
      barClass: 'bg-slate-400',
    },
  ];

  const pieData = pipelineBreakdown.filter((item) => item.value > 0);

  return (
    <div className="space-y-6">
      {/* Executive Welcome / Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl border border-indigo-100 bg-gradient-to-br from-white via-indigo-50/40 to-violet-50/60 p-6 shadow-xs sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-12 h-48 w-48 rounded-full bg-indigo-200/30 blur-3xl" />
        <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-100/80 px-3 py-1 text-xs font-semibold text-indigo-700 ring-1 ring-inset ring-indigo-600/15">
              <Sparkles className="h-3.5 w-3.5" />
              Five-Agent LangGraph Screening
            </div>
            <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Recruitment Command Center
            </h1>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
              Monitor talent quality, review AI-generated fit scores and recommendations, and make
              faster human-in-the-loop hiring decisions.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/jobs"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-xs transition hover:border-slate-400 hover:bg-slate-50"
            >
              <Briefcase className="h-4 w-4 text-slate-500" />
              Manage Jobs
            </Link>
            <Link
              to="/upload"
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm shadow-indigo-600/20 transition hover:bg-indigo-700"
            >
              <Upload className="h-4 w-4" />
              Upload Resumes
            </Link>
          </div>
        </div>
      </section>

      {/* Primary KPI Summary Cards */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summaryCards.map((card) => {
          const Icon = card.icon;
          return (
            <Link
              key={card.label}
              to={card.to}
              className="group relative overflow-hidden rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xs transition duration-200 hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-md"
            >
              <div className={`absolute inset-x-0 top-0 h-1 bg-gradient-to-r ${card.accent}`} />
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-medium text-slate-500">{card.label}</p>
                  <p className="mt-2.5 text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
                    {card.value}
                  </p>
                </div>
                <div
                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ring-1 ring-inset transition group-hover:scale-105 ${card.iconBg}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <div className="mt-4 flex items-center justify-between gap-2 text-xs">
                <span className="truncate text-slate-500">{card.sublabel}</span>
                <span className={`shrink-0 rounded-full px-2 py-0.5 font-semibold tabular-nums ${card.badgeClass}`}>
                  {card.badge}
                </span>
              </div>
            </Link>
          );
        })}
      </section>

      {/* AI Screening Progress & Quick Insights Strip */}
      <section className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                <FileSearch className="h-4.5 w-4.5" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-slate-900">AI Screening Completion</h2>
                <p className="text-xs text-slate-500">
                  {screenedCount} of {stats.total_applications} applications evaluated by the
                  five-agent pipeline
                </p>
              </div>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700 tabular-nums">
              {screenedPercent}% complete
            </span>
          </div>

          <div className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-violet-500 to-emerald-500 transition-all duration-700"
              style={{ width: `${screenedPercent}%` }}
            />
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700 ring-1 ring-inset ring-emerald-600/20">
              <UserCheck className="h-3.5 w-3.5" />
              {screenedCount} Screened
            </span>
            {stats.pending_count > 0 ? (
              <Link
                to="/jobs"
                className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1 font-medium text-amber-700 ring-1 ring-inset ring-amber-600/20 hover:bg-amber-100"
              >
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-amber-500" />
                {stats.pending_count} Pending Screening →
              </Link>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-1 font-medium text-slate-600">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
                All caught up
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">Average AI Fit Score</p>
              <div className="mt-2 flex items-baseline gap-1.5">
                <span className="text-3xl font-bold tracking-tight text-slate-900 tabular-nums">
                  {stats.average_score > 0 ? stats.average_score.toFixed(1) : '—'}
                </span>
                {stats.average_score > 0 && (
                  <span className="text-sm font-medium text-slate-400">/ 100</span>
                )}
              </div>
            </div>
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50 text-amber-600 ring-1 ring-inset ring-amber-600/15">
              <TrendingUp className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-4">
            <ScoreBar score={stats.average_score > 0 ? stats.average_score : null} showValue={false} />
            <p className="mt-2 text-xs text-slate-500">
              {stats.average_score >= 75
                ? 'Strong overall candidate pool quality.'
                : stats.average_score >= 50
                  ? 'Balanced pool — review mid-band profiles closely.'
                  : stats.average_score > 0
                    ? 'Consider widening sourcing or adjusting job criteria.'
                    : 'Screen candidates to calculate average fit score.'}
            </p>
          </div>
        </div>
      </section>

      {/* Analytics Visualizations */}
      <section className="grid gap-6 lg:grid-cols-12">
        {/* Color-coded Score Distribution Bar Chart */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-slate-900">AI Score Distribution</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Candidate count across fit score bands (color-coded by threshold tier)
              </p>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-slate-500">
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-rose-500" /> Low
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-amber-500" /> Review
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-emerald-500" /> Strong
              </span>
            </div>
          </div>

          <div className="mt-5 h-68">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.score_distribution} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                <XAxis
                  dataKey="range"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 12, fill: '#475569', fontWeight: 500 }}
                />
                <YAxis
                  allowDecimals={false}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 12, fill: '#64748b' }}
                />
                <Tooltip
                  cursor={{ fill: '#f1f5f9' }}
                  contentStyle={{
                    borderRadius: '12px',
                    border: '1px solid #e2e8f0',
                    boxShadow: '0 4px 16px rgba(15,23,42,0.08)',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" name="Candidates" radius={[8, 8, 0, 0]} maxBarSize={68}>
                  {stats.score_distribution.map((entry) => (
                    <Cell
                      key={entry.range}
                      fill={SCORE_BAND_COLORS[entry.range] ?? '#4f46e5'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pipeline Status Donut Chart + Breakdown Legend */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-5">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Pipeline Breakdown</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Final candidate decisions across all open jobs
            </p>
          </div>

          {pieData.length === 0 ? (
            <div className="flex h-64 items-center justify-center text-sm text-slate-400">
              No application data yet.
            </div>
          ) : (
            <div className="mt-4 flex flex-col items-center gap-5 sm:flex-row lg:flex-col xl:flex-row">
              <div className="relative h-48 w-48 shrink-0">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={pieData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={56}
                      outerRadius={80}
                      paddingAngle={3}
                      stroke="none"
                    >
                      {pieData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        borderRadius: '10px',
                        border: '1px solid #e2e8f0',
                        fontSize: '12px',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-2xl font-bold text-slate-900 tabular-nums">
                    {stats.total_applications}
                  </span>
                  <span className="text-[11px] font-medium text-slate-500">Applications</span>
                </div>
              </div>

              <div className="w-full flex-1 space-y-3">
                {pipelineBreakdown.map((item) => {
                  const pct = getPercent(item.value, stats.total_applications);
                  return (
                    <div key={item.name}>
                      <div className="mb-1 flex items-center justify-between text-xs">
                        <span className="inline-flex items-center gap-2 font-medium text-slate-700">
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: item.color }}
                          />
                          {item.name}
                        </span>
                        <span className="font-semibold text-slate-800 tabular-nums">
                          {item.value}{' '}
                          <span className="font-normal text-slate-400">({pct}%)</span>
                        </span>
                      </div>
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${item.barClass}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Recent Applications Table */}
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-6 py-4">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Recent Applications</h2>
            <p className="text-xs text-slate-500">
              Latest candidate activity with AI screening status and score alignment
            </p>
          </div>
          <Link
            to="/candidates"
            className="inline-flex items-center gap-1 rounded-lg bg-slate-50 px-3 py-1.5 text-xs font-semibold text-indigo-600 ring-1 ring-inset ring-slate-200 transition hover:bg-indigo-50 hover:ring-indigo-200"
          >
            View all candidates <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {stats.recent_screenings.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Sparkles}
              title="No candidates yet"
              description="Create your first job posting, upload a resume (or try a built-in sample resume), and run the five-agent LangGraph screening pipeline."
              action={
                <Link
                  to="/jobs"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                >
                  Create Your First Job
                </Link>
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50/90 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-6 py-3">Candidate</th>
                  <th className="px-6 py-3">Role</th>
                  <th className="w-44 px-6 py-3">AI Fit Score</th>
                  <th className="px-6 py-3">Screening Status</th>
                  <th className="px-6 py-3">Skills</th>
                  <th className="px-6 py-3">Updated</th>
                  <th className="px-6 py-3 text-right">Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {stats.recent_screenings.map((app) => {
                  const overridden =
                    app.overall_score !== null && app.final_status !== app.ai_status;
                  return (
                    <tr key={app.id} className="transition hover:bg-slate-50/90">
                      <td className="px-6 py-3.5">
                        <div className="flex items-center gap-3">
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-indigo-100 to-violet-100 text-xs font-bold text-indigo-700">
                            {getInitials(app.candidate_name)}
                          </div>
                          <div className="min-w-0">
                            <Link
                              to={`/candidates/${app.id}`}
                              className="block truncate font-semibold text-slate-900 hover:text-indigo-600"
                            >
                              {app.candidate_name}
                            </Link>
                            <p className="truncate text-xs text-slate-500">
                              {app.candidate_email || app.resume_filename}
                            </p>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-3.5">
                        <span className="inline-flex rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                          {app.job_title}
                        </span>
                      </td>
                      <td className="px-6 py-3.5">
                        <ScoreBar score={app.overall_score} />
                      </td>
                      <td className="px-6 py-3.5">
                        <div className="flex flex-col items-start gap-1">
                          <StatusBadge status={app.final_status} />
                          {overridden ? (
                            <span className="text-[11px] font-medium text-indigo-600">
                              Override (AI: {app.ai_status})
                            </span>
                          ) : app.overall_score !== null ? (
                            <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                              <Sparkles className="h-3 w-3 text-indigo-400" /> AI Screened
                            </span>
                          ) : (
                            <span className="text-[11px] text-slate-400">Awaiting AI run</span>
                          )}
                        </div>
                      </td>
                      <td className="px-6 py-3.5 text-xs whitespace-nowrap">
                        {app.overall_score !== null ? (
                          <div className="flex items-center gap-1.5 tabular-nums">
                            <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-700">
                              +{app.matched_skills_count}
                            </span>
                            <span className="rounded bg-rose-50 px-1.5 py-0.5 font-medium text-rose-600">
                              -{app.missing_skills_count}
                            </span>
                          </div>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-6 py-3.5 text-xs text-slate-500 whitespace-nowrap">
                        {formatDate(app.updated_at)}
                      </td>
                      <td className="px-6 py-3.5 text-right whitespace-nowrap">
                        <Link
                          to={`/candidates/${app.id}`}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 transition hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700"
                        >
                          Open <ArrowRight className="h-3 w-3" />
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
