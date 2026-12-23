import type { CandidateStatus } from '../../types';
import { getStatusBadgeClasses } from '../../utils/formatters';

function getDotColor(status: CandidateStatus): string {
  switch (status) {
    case 'Shortlisted':
      return 'bg-emerald-500';
    case 'Under Review':
      return 'bg-amber-500';
    case 'Rejected':
      return 'bg-rose-500';
    default:
      return 'bg-slate-400';
  }
}

export function StatusBadge({
  status,
  showDot = true,
}: {
  status: CandidateStatus;
  showDot?: boolean;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${getStatusBadgeClasses(
        status
      )}`}
    >
      {showDot && (
        <span
          className={`h-1.5 w-1.5 rounded-full ${getDotColor(status)} ${
            status === 'Pending' ? 'animate-pulse' : ''
          }`}
        />
      )}
      {status}
    </span>
  );
}
