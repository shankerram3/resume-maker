/**
 * Dynamic Resume Engine - API Service Layer
 */
import type {
  AuthTokens,
  LoginCredentials,
  RegisterData,
  Profile,
  ProfileFormData,
  Experience,
  ExperienceFormData,
  ExperienceBullet,
  Project,
  JobDescription,
  JobFormData,
  GapAnalysis,
  TailoredContent,
  GeneratedResume,
  GeneratedCoverLetter,
  PipelineResult,
  Education,
  Skill,
  Achievement,
  AchievementFormData,
} from '../types';

export const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// =============================================================================
// HTTP CLIENT
// =============================================================================

class ApiClient {
  private baseUrl: string;
  private token: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
    // Load token from localStorage on init
    this.token = localStorage.getItem('access_token');
  }

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('access_token', token);
    } else {
      localStorage.removeItem('access_token');
    }
  }

  getToken(): string | null {
    return this.token;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (this.token) {
      (headers as Record<string, string>)['Authorization'] = `Bearer ${this.token}`;
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    // Handle empty responses
    const text = await response.text();
    return text ? JSON.parse(text) : (null as unknown as T);
  }

  get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'GET' });
  }

  post<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  put<T>(endpoint: string, data: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  patch<T>(endpoint: string, data: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'DELETE' });
  }
}

export const api = new ApiClient(API_BASE);

// =============================================================================
// AUTH SERVICE
// =============================================================================

export const authService = {
  async login(credentials: LoginCredentials): Promise<AuthTokens> {
    // OAuth2 password flow uses form data
    const formData = new URLSearchParams();
    formData.append('username', credentials.email);
    formData.append('password', credentials.password);

    const response = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Login failed' }));
      throw new Error(error.detail);
    }

    const tokens: AuthTokens = await response.json();
    api.setToken(tokens.access_token);
    return tokens;
  },

  async register(data: RegisterData): Promise<AuthTokens> {
    const tokens = await api.post<AuthTokens>('/auth/register', {
      email: data.email,
      password: data.password,
    });
    api.setToken(tokens.access_token);
    return tokens;
  },

  async getCurrentUser() {
    return api.get<{ id: string; email: string }>('/auth/me');
  },

  logout() {
    api.setToken(null);
  },

  isAuthenticated(): boolean {
    return !!api.getToken();
  },
};

// =============================================================================
// PROFILE SERVICE
// =============================================================================

export const profileService = {
  async getProfile(): Promise<Profile | null> {
    try {
      const res = await api.get<{ profile: Profile | null }>('/profiles/me');
      return res?.profile || null;
    } catch {
      return null;
    }
  },

  async createProfile(data: ProfileFormData): Promise<Profile> {
    return api.post<Profile>('/profiles/basic', data);
  },

  async updateProfile(data: Partial<ProfileFormData>): Promise<Profile> {
    return api.patch<Profile>('/profiles/me', data);
  },

  // Education
  async getEducation(): Promise<Education[]> {
    return api.get<Education[]>('/profiles/education');
  },

  async addEducation(data: Omit<Education, 'id' | 'user_id' | 'created_at' | 'updated_at'>): Promise<Education> {
    return api.post<Education>('/profiles/education', data);
  },

  async updateEducation(id: string, data: Partial<Education>): Promise<Education> {
    return api.patch<Education>(`/profiles/education/${id}`, data);
  },

  async deleteEducation(id: string): Promise<void> {
    return api.delete(`/profiles/education/${id}`);
  },

  // Skills
  async getSkills(): Promise<Skill[]> {
    return api.get<Skill[]>('/profiles/skills');
  },

  async addSkill(data: Omit<Skill, 'id' | 'user_id' | 'created_at'>): Promise<Skill> {
    return api.post<Skill>('/profiles/skills', data);
  },

  async deleteSkill(id: string): Promise<void> {
    return api.delete(`/profiles/skills/${id}`);
  },

  async bulkAddSkills(skills: Array<{ name: string; category: string }>): Promise<Skill[]> {
    return api.post<Skill[]>('/profiles/skills/bulk', { skills });
  },

  // Achievements
  async getAchievements(): Promise<Achievement[]> {
    return api.get<Achievement[]>('/profiles/achievements');
  },

  async addAchievement(data: AchievementFormData): Promise<Achievement> {
    return api.post<Achievement>('/profiles/achievements', data);
  },

  async updateAchievement(id: string, data: Partial<AchievementFormData>): Promise<Achievement> {
    return api.patch<Achievement>(`/profiles/achievements/${id}`, data);
  },

  async deleteAchievement(id: string): Promise<void> {
    return api.delete(`/profiles/achievements/${id}`);
  },
};

// =============================================================================
// EXPERIENCE SERVICE
// =============================================================================

export const experienceService = {
  async getAll(): Promise<Experience[]> {
    return api.get<Experience[]>('/experiences');
  },

  async getById(id: string): Promise<Experience> {
    return api.get<Experience>(`/experiences/${id}`);
  },

  async create(data: ExperienceFormData): Promise<Experience> {
    return api.post<Experience>('/experiences', data);
  },

  async update(id: string, data: Partial<ExperienceFormData>): Promise<Experience> {
    return api.patch<Experience>(`/experiences/${id}`, data);
  },

  async delete(id: string): Promise<void> {
    return api.delete(`/experiences/${id}`);
  },

  // Processing
  async process(id: string): Promise<Experience> {
    return api.post<Experience>(`/experiences/${id}/process`);
  },

  async processAll(): Promise<{ processed: number }> {
    return api.post<{ processed: number }>('/experiences/process-all');
  },

  // Bullets
  async addBullet(experienceId: string, text: string): Promise<ExperienceBullet> {
    return api.post<ExperienceBullet>(`/experiences/${experienceId}/bullets`, {
      original_text: text,
    });
  },

  async updateBullet(
    experienceId: string,
    bulletId: string,
    data: Partial<ExperienceBullet>
  ): Promise<ExperienceBullet> {
    return api.patch<ExperienceBullet>(
      `/experiences/${experienceId}/bullets/${bulletId}`,
      data
    );
  },

  async deleteBullet(experienceId: string, bulletId: string): Promise<void> {
    return api.delete(`/experiences/${experienceId}/bullets/${bulletId}`);
  },

  async optimizeBullets(experienceId: string, targetKeywords?: string[]): Promise<ExperienceBullet[]> {
    return api.post<ExperienceBullet[]>(`/experiences/${experienceId}/optimize`, {
      target_keywords: targetKeywords,
    });
  },

  async generateBullets(experienceId: string, count: number = 5): Promise<ExperienceBullet[]> {
    return api.post<ExperienceBullet[]>(`/experiences/${experienceId}/generate-bullets`, {
      count,
    });
  },
};

// =============================================================================
// PROJECT SERVICE
// =============================================================================

export const projectService = {
  async getAll(): Promise<Project[]> {
    return api.get<Project[]>('/experiences/projects');
  },

  async getById(id: string): Promise<Project> {
    return api.get<Project>(`/experiences/projects/${id}`);
  },

  async create(data: Omit<Project, 'id' | 'user_id' | 'is_processed' | 'bullets' | 'created_at' | 'updated_at'>): Promise<Project> {
    return api.post<Project>('/experiences/projects', data);
  },

  async update(id: string, data: Partial<Project>): Promise<Project> {
    return api.patch<Project>(`/experiences/projects/${id}`, data);
  },

  async delete(id: string): Promise<void> {
    return api.delete(`/experiences/projects/${id}`);
  },

  async process(id: string): Promise<Project> {
    return api.post<Project>(`/experiences/projects/${id}/process`);
  },
};

// =============================================================================
// JOB SERVICE
// =============================================================================

export const jobService = {
  async getAll(): Promise<JobDescription[]> {
    return api.get<JobDescription[]>('/jobs');
  },

  async getById(id: string): Promise<JobDescription> {
    return api.get<JobDescription>(`/jobs/${id}`);
  },

  async create(data: JobFormData): Promise<JobDescription> {
    // Backend expects raw_text and url fields
    const payload = {
      company: data.company,
      title: data.title,
      raw_text: data.raw_description,
      url: data.job_url,
      location: data.location,
    };
    return api.post<JobDescription>('/jobs', payload);
  },

  async update(id: string, data: Partial<JobFormData>): Promise<JobDescription> {
    const payload: Record<string, unknown> = { ...data };
    if (payload.raw_description !== undefined) {
      payload.raw_text = payload.raw_description;
      delete payload.raw_description;
    }
    if (payload.job_url !== undefined) {
      payload.url = payload.job_url;
      delete payload.job_url;
    }
    return api.patch<JobDescription>(`/jobs/${id}`, payload);
  },

  async delete(id: string): Promise<void> {
    return api.delete(`/jobs/${id}`);
  },

  async analyze(id: string): Promise<JobDescription> {
    return api.post<JobDescription>(`/jobs/${id}/analyze`);
  },

  async parseFromUrl(url: string): Promise<{ raw_description: string; company?: string; title?: string }> {
    return api.post<{ raw_description: string; company?: string; title?: string }>(
      '/jobs/parse-url',
      { url }
    );
  },
};

// =============================================================================
// GENERATION SERVICE
// =============================================================================

export const generateService = {
  async analyzeGap(jobId: string): Promise<GapAnalysis> {
    return api.post<GapAnalysis>(`/generate/analyze/${jobId}`);
  },

  async selectContent(jobId: string): Promise<TailoredContent> {
    return api.post<TailoredContent>(`/generate/select/${jobId}`);
  },

  async generateResume(
    jobId: string,
    options?: {
      tailored_content?: TailoredContent;
      template?: string;
    }
  ): Promise<GeneratedResume> {
    return api.post<GeneratedResume>('/generate/resume', {
      job_id: jobId,
      ...options,
    });
  },

  async getResume(resumeId: string): Promise<GeneratedResume> {
    return api.get<GeneratedResume>(`/generate/resume/${resumeId}`);
  },

  async getResumesByJob(jobId: string): Promise<GeneratedResume[]> {
    return api.get<GeneratedResume[]>(`/generate/resumes/job/${jobId}`);
  },

  async downloadPdf(resumeId: string): Promise<Blob> {
    const response = await fetch(`${API_BASE}/generate/resume/${resumeId}/pdf`, {
      headers: {
        Authorization: `Bearer ${api.getToken()}`,
      },
    });
    if (!response.ok) throw new Error('Failed to download PDF');
    return response.blob();
  },

  async getLatex(resumeId: string): Promise<string> {
    const result = await api.get<{ latex_source: string }>(`/generate/resume/${resumeId}/latex`);
    return result.latex_source;
  },

  async recompilePdf(resumeId: string, latexSource: string): Promise<GeneratedResume> {
    return api.post<GeneratedResume>(`/generate/resume/${resumeId}/recompile`, {
      latex_source: latexSource,
    });
  },

  async generateCoverLetter(
    jobId: string,
    options?: {
      resume_id?: string;
      tone?: string;
    }
  ): Promise<GeneratedCoverLetter> {
    return api.post<GeneratedCoverLetter>('/generate/cover-letter', {
      job_id: jobId,
      ...options,
    });
  },

  async runPipeline(
    jobId: string,
    options?: {
      include_cover_letter?: boolean;
      template?: string;
    }
  ): Promise<PipelineResult> {
    return api.post<PipelineResult>(`/generate/pipeline/${jobId}`, options);
  },
};

// =============================================================================
// EXPORT DEFAULT
// =============================================================================

export default {
  auth: authService,
  profile: profileService,
  experience: experienceService,
  project: projectService,
  job: jobService,
  generate: generateService,
};
