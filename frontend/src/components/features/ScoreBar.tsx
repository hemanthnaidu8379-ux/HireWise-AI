import { getScoreColorClasses } from '../../utils/formatters';

export function ScoreBar({
  score,
  label,
  showValue = true,
}: {
  score: number | null;
  label?: string;
  showValue?: boolean;
}) {
  const colors = getScoreColorClasses(score);
  const width = score === null ? 0 : Math.min(100, Math.max(0, score));

  return (
    <div className="w-full">
      {(label || showValue) && (
        <div className="mb-1 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-600">{label}</span>
          {showValue && (
            <span className={`font-semibold ${colors.text}`}>
              {score === null ? '—' : `${score.toFixed(1)}/100`}
            </span>
          )}
        </div>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-500 ${colors.bar}`}
          style={{ width: `${width}%` }}
        />
      </div>
    </div>
  );
}
