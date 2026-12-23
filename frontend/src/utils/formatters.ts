import type { CandidateStatus } from '../types';

export function formatDate(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

export function getStatusBadgeClasses(status: CandidateStatus): string {
  switch (status) {
    case 'Shortlisted':
      return 'bg-emerald-50 text-emerald-700 ring-emerald-600/20';
    case 'Under Review':
      return 'bg-amber-50 text-amber-700 ring-amber-600/20';
    case 'Rejected':
      return 'bg-rose-50 text-rose-700 ring-rose-600/20';
    default:
      return 'bg-slate-100 text-slate-600 ring-slate-500/20';
  }
}

export function getScoreColorClasses(score: number | null): {
  text: string;
  bar: string;
  ring: string;
} {
  if (score === null) {
    return { text: 'text-slate-400', bar: 'bg-slate-300', ring: 'border-slate-200' };
  }
  if (score >= 75) {
    return { text: 'text-emerald-600', bar: 'bg-emerald-500', ring: 'border-emerald-200' };
  }
  if (score >= 50) {
    return { text: 'text-amber-600', bar: 'bg-amber-500', ring: 'border-amber-200' };
  }
  return { text: 'text-rose-600', bar: 'bg-rose-500', ring: 'border-rose-200' };
}

export function parseCommaSeparatedList(raw: string): string[] {
  return raw
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}
