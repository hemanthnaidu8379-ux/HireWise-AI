import type {
  ApplicationDetail,
  ApplicationSummary,
  BatchScreeningResponse,
  CandidateStatus,
  DashboardStats,
  HealthStatus,
  Job,
  JobFormData,
  UploadResponse,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`, options);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) message = payload.detail;
    } catch {
      // Keep default status message when body is not JSON
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  getHealth(): Promise<HealthStatus> {
    return request<HealthStatus>('/health');
  },

  getDashboardStats(): Promise<DashboardStats> {
    return request<DashboardStats>('/api/dashboard/stats');
  },

  // Jobs
  listJobs(): Promise<Job[]> {
    return request<Job[]>('/api/jobs');
  },

  createJob(data: JobFormData): Promise<Job> {
    return request<Job>('/api/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  updateJob(jobId: number, data: Partial<JobFormData>): Promise<Job> {
    return request<Job>(`/api/jobs/${jobId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  deleteJob(jobId: number): Promise<{ message: string; id: number }> {
    return request(`/api/jobs/${jobId}`, { method: 'DELETE' });
  },

  // Candidates & Uploads
  listCandidates(params: {
    jobId?: number | null;
    status?: string;
    search?: string;
    sortBy?: string;
  } = {}): Promise<ApplicationSummary[]> {
    const query = new URLSearchParams();
    if (params.jobId) query.set('job_id', String(params.jobId));
    if (params.status && params.status !== 'All') query.set('status', params.status);
    if (params.search?.trim()) query.set('search', params.search.trim());
    if (params.sortBy) query.set('sort_by', params.sortBy);
    const qs = query.toString();
    return request<ApplicationSummary[]>(`/api/candidates${qs ? `?${qs}` : ''}`);
  },

  getCandidateDetail(applicationId: number): Promise<ApplicationDetail> {
    return request<ApplicationDetail>(`/api/candidates/${applicationId}`);
  },

  getResumeUrl(applicationId: number, download = false): string {
    const query = download ? '?download=true' : '';
    return `${API_BASE}/api/candidates/${applicationId}/resume${query}`;
  },

  uploadResumes(jobId: number, files: File[], autoScreen: boolean): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('job_id', String(jobId));
    formData.append('auto_screen', String(autoScreen));
    files.forEach((file) => formData.append('files', file));
    return request<UploadResponse>('/api/candidates/upload', {
      method: 'POST',
      body: formData,
    });
  },

  listSampleResumes(): Promise<string[]> {
    return request<string[]>('/api/candidates/sample-resumes');
  },

  loadSampleResume(jobId: number, filename: string): Promise<ApplicationSummary> {
    return request<ApplicationSummary>('/api/candidates/load-sample', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job_id: jobId, filename }),
    });
  },

  updateReview(
    applicationId: number,
    payload: { final_status?: CandidateStatus; recruiter_notes?: string }
  ): Promise<ApplicationDetail> {
    return request<ApplicationDetail>(`/api/candidates/${applicationId}/review`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  deleteApplication(applicationId: number): Promise<{ message: string; id: number }> {
    return request(`/api/candidates/${applicationId}`, { method: 'DELETE' });
  },

  // LangGraph AI Screening
  runScreening(applicationId: number): Promise<ApplicationDetail> {
    return request<ApplicationDetail>(`/api/screening/run/${applicationId}`, {
      method: 'POST',
    });
  },

  runBatchScreening(jobId: number): Promise<BatchScreeningResponse> {
    return request<BatchScreeningResponse>(`/api/screening/run-job/${jobId}`, {
      method: 'POST',
    });
  },
};
