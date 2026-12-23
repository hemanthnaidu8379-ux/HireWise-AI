import { useState, type FormEvent } from 'react';
import { X } from 'lucide-react';
import type { Job, JobFormData } from '../../types';
import { parseCommaSeparatedList } from '../../utils/formatters';

interface JobFormModalProps {
  initialJob?: Job | null;
  onClose: () => void;
  onSubmit: (data: JobFormData) => Promise<void>;
}

export function JobFormModal({ initialJob, onClose, onSubmit }: JobFormModalProps) {
  const [title, setTitle] = useState(initialJob?.title ?? '');
  const [department, setDepartment] = useState(initialJob?.department ?? 'Engineering');
  const [experienceLevel, setExperienceLevel] = useState(
    initialJob?.experience_level ?? 'Entry Level (0-2 yrs)'
  );
  const [requiredSkillsText, setRequiredSkillsText] = useState(
    initialJob?.required_skills.join(', ') ?? ''
  );
  const [niceSkillsText, setNiceSkillsText] = useState(
    initialJob?.nice_to_have_skills.join(', ') ?? ''
  );
  const [description, setDescription] = useState(initialJob?.description ?? '');
  const [shortlistThreshold, setShortlistThreshold] = useState(
    initialJob?.shortlist_threshold ?? 75
  );
  const [reviewThreshold, setReviewThreshold] = useState(initialJob?.review_threshold ?? 50);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (reviewThreshold >= shortlistThreshold) {
      setError('Review threshold must be lower than the shortlist threshold.');
      return;
    }

    setSaving(true);
    try {
      await onSubmit({
        title: title.trim(),
        department: department.trim(),
        experience_level: experienceLevel.trim(),
        description: description.trim(),
        required_skills: parseCommaSeparatedList(requiredSkillsText),
        nice_to_have_skills: parseCommaSeparatedList(niceSkillsText),
        shortlist_threshold: shortlistThreshold,
        review_threshold: reviewThreshold,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save job.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
      <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <h2 className="text-lg font-semibold text-slate-900">
            {initialJob ? 'Edit Job Posting' : 'Create New Job Posting'}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-6">
          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Job Title *</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Junior Full-Stack Developer"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Department *</label>
              <input
                type="text"
                required
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                placeholder="e.g., Engineering"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">Experience Level</label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              <option>Internship / Fresher</option>
              <option>Entry Level (0-2 yrs)</option>
              <option>Mid Level (2-5 yrs)</option>
              <option>Senior (5+ yrs)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Required Skills <span className="text-slate-400 font-normal">(comma-separated)</span>
            </label>
            <input
              type="text"
              value={requiredSkillsText}
              onChange={(e) => setRequiredSkillsText(e.target.value)}
              placeholder="Python, FastAPI, React, TypeScript, SQL"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Nice-to-Have Skills{' '}
              <span className="text-slate-400 font-normal">(comma-separated)</span>
            </label>
            <input
              type="text"
              value={niceSkillsText}
              onChange={(e) => setNiceSkillsText(e.target.value)}
              placeholder="LangChain, Tailwind CSS, Docker"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700">
              Job Description *
            </label>
            <textarea
              required
              minLength={10}
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe key responsibilities, projects, and expectations..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="grid gap-4 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Shortlist Threshold (≥ {shortlistThreshold})
              </label>
              <input
                type="range"
                min={20}
                max={95}
                value={shortlistThreshold}
                onChange={(e) => setShortlistThreshold(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Under Review Threshold (≥ {reviewThreshold})
              </label>
              <input
                type="range"
                min={10}
                max={90}
                value={reviewThreshold}
                onChange={(e) => setReviewThreshold(Number(e.target.value))}
                className="w-full accent-amber-500"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
            >
              {saving ? 'Saving...' : initialJob ? 'Save Changes' : 'Create Job'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
