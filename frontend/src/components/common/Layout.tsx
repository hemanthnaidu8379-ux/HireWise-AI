import { useEffect, useState, type ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import {
  Briefcase,
  Cpu,
  LayoutDashboard,
  Menu,
  Sparkles,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { api } from '../../services/api';
import type { HealthStatus } from '../../types';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/jobs', label: 'Jobs', icon: Briefcase },
  { to: '/upload', label: 'Upload & Screen', icon: Upload },
  { to: '/candidates', label: 'Candidates', icon: Users },
];

function getPageTitle(pathname: string): { title: string; subtitle: string } {
  if (pathname === '/') {
    return { title: 'Dashboard', subtitle: 'Recruitment analytics & AI screening overview' };
  }
  if (pathname.startsWith('/jobs')) {
    return { title: 'Job Postings', subtitle: 'Roles, skills & LangGraph cutoffs' };
  }
  if (pathname.startsWith('/upload')) {
    return { title: 'Upload & Screen', subtitle: 'Add resumes & trigger AI screening' };
  }
  if (pathname.startsWith('/candidates/')) {
    return { title: 'Candidate Report', subtitle: 'Five-agent AI evaluation & recruiter decision' };
  }
  if (pathname.startsWith('/candidates')) {
    return { title: 'Candidates', subtitle: 'Filter, rank & review screened talent' };
  }
  return { title: 'HireWise AI', subtitle: 'Intelligent Recruitment Automation' };
}

export function Layout({ children }: { children: ReactNode }) {
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then((data) => {
        setHealth(data);
        setApiOnline(true);
      })
      .catch(() => setApiOnline(false));
  }, []);

  const pageMeta = getPageTitle(location.pathname);

  const SidebarContent = (
    <div className="flex h-full flex-col bg-slate-950 text-slate-100 border-r border-slate-800/80">
      {/* Brand header */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-800/80">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-md shadow-indigo-500/20">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <p className="text-base font-bold tracking-tight text-white">HireWise AI</p>
          <p className="text-[11px] font-medium text-indigo-300/90">5-Agent Recruitment AI</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-5">
        <p className="px-3 mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
          Workspace
        </p>
        <div className="space-y-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/95 text-white shadow-sm shadow-indigo-600/30'
                    : 'text-slate-300 hover:bg-slate-900 hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </div>

        {/* AI Engine badge */}
        <div className="mt-6 rounded-xl border border-indigo-500/20 bg-indigo-500/10 p-3.5">
          <div className="flex items-center gap-2 text-indigo-300">
            <Cpu className="h-4 w-4 shrink-0" />
            <p className="text-xs font-semibold">LangGraph Pipeline</p>
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-slate-300/90">
            Parser → JD Analyzer → Matcher → Evaluator → Recommendation
          </p>
        </div>
      </nav>

      {/* Live system status */}
      <div className="m-3 rounded-xl border border-slate-800 bg-slate-900/90 p-3.5 text-xs">
        <p className="font-semibold text-slate-200 mb-2">System Status</p>
        <div className="flex items-center gap-2 text-slate-300">
          <span
            className={`h-2 w-2 rounded-full ${
              apiOnline === true
                ? 'bg-emerald-400 shadow-xs shadow-emerald-400/60'
                : apiOnline === false
                  ? 'bg-rose-400'
                  : 'bg-slate-500 animate-pulse'
            }`}
          />
          <span>
            {apiOnline === true
              ? 'FastAPI Connected'
              : apiOnline === false
                ? 'Backend Offline'
                : 'Checking API...'}
          </span>
        </div>
        {health && (
          <div className="mt-1.5 flex items-center gap-2 text-slate-300">
            <span
              className={`h-2 w-2 rounded-full ${
                health.gemini_configured ? 'bg-emerald-400' : 'bg-amber-400'
              }`}
            />
            <span className="truncate" title={health.model}>
              {health.gemini_configured ? `Gemini Ready (${health.model})` : 'Gemini Key Missing'}
            </span>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col">
        {SidebarContent}
      </aside>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/60 backdrop-blur-xs"
            onClick={() => setSidebarOpen(false)}
          />
          <div className="relative flex w-64 max-w-full flex-col shadow-2xl">
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
              aria-label="Close navigation menu"
            >
              <X className="h-5 w-5" />
            </button>
            {SidebarContent}
          </div>
        </div>
      )}

      {/* Main area */}
      <div className="flex flex-1 flex-col lg:pl-64">
        {/* Top bar (mobile + desktop SaaS header) */}
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-slate-900 sm:text-base">
                {pageMeta.title}
              </p>
              <p className="hidden truncate text-xs text-slate-500 sm:block">
                {pageMeta.subtitle}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <span
              className={`hidden sm:inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium ring-1 ring-inset ${
                apiOnline === true && health?.gemini_configured
                  ? 'bg-emerald-50 text-emerald-700 ring-emerald-600/20'
                  : apiOnline === false
                    ? 'bg-rose-50 text-rose-700 ring-rose-600/20'
                    : 'bg-amber-50 text-amber-700 ring-amber-600/20'
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  apiOnline === true && health?.gemini_configured
                    ? 'bg-emerald-500'
                    : apiOnline === false
                      ? 'bg-rose-500'
                      : 'bg-amber-500 animate-pulse'
                }`}
              />
              {apiOnline === true && health?.gemini_configured
                ? 'AI Engine Online'
                : apiOnline === false
                  ? 'API Offline'
                  : 'Setup Needed'}
            </span>
            <Link
              to="/upload"
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white shadow-xs transition hover:bg-indigo-700 sm:text-sm sm:px-3.5"
            >
              <Upload className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Upload</span>
            </Link>
          </div>
        </header>

        {health && !health.gemini_configured && (
          <div className="border-b border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800 sm:px-6 lg:px-8">
            <strong>Gemini API key not configured yet:</strong> Copy{' '}
            <code className="rounded bg-amber-100 px-1 py-0.5">backend/.env.example</code> to{' '}
            <code className="rounded bg-amber-100 px-1 py-0.5">backend/.env</code>, add your{' '}
            <code className="rounded bg-amber-100 px-1 py-0.5">GOOGLE_API_KEY</code>, and restart the
            backend to run live AI screening.
          </div>
        )}

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
