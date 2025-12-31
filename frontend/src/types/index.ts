/**
 * Dynamic Resume Engine - TypeScript Types
 */

// =============================================================================
// USER & AUTH
// =============================================================================

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData extends LoginCredentials {
  confirm_password: string;
}

// =============================================================================
// PROFILE
// =============================================================================

export interface Profile {
  id: string;
  user_id: string;
  full_name: string;
  headline?: string;
  email: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  summary?: string;
  created_at: string;
  updated_at: string;
}

export interface ProfileFormData {
  full_name: string;
  headline?: string;
  email: string;
  phone?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  summary?: string;
}

// =============================================================================
// EDUCATION
// =============================================================================

export interface Education {
  id: string;
  user_id: string;
  institution: string;
  degree: string;
  field_of_study: string;
  start_date: string;
  end_date?: string;
  gpa?: number;
  honors?: string;
  relevant_coursework?: string[];
  created_at: string;
  updated_at: string;
}

// =============================================================================
// SKILLS
// =============================================================================

export interface Skill {
  id: string;
  user_id: string;
  name: string;
  category: string;
  proficiency_level?: 'beginner' | 'intermediate' | 'advanced' | 'expert';
  years_experience?: number;
  created_at: string;
}

// =============================================================================
// ACHIEVEMENTS
// =============================================================================

export interface Achievement {
  id: string;
  user_id: string;
  title: string;
  description?: string;
  achieved_date?: string;
  category?: string;
  url?: string;
  created_at: string;
  updated_at: string;
}

export interface AchievementFormData {
  title: string;
  description?: string;
  achieved_date?: string;
  category?: string;
  url?: string;
}

// =============================================================================
// EXPERIENCE
// =============================================================================

export interface ExperienceBullet {
  id: string;
  experience_id: string;
  original_text: string;
  optimized_text?: string;
  action_verb?: string;
  has_placeholder: boolean;
  keywords: string[];
  category?: 'technical' | 'leadership' | 'impact' | 'collaboration';
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProcessedMetadata {
  core_competencies: string[];
  technical_stack: string[];
  leadership_markers: string[];
  quantifiable_results: string[];
  action_verbs: string[];
}

export interface Experience {
  id: string;
  user_id: string;
  company: string;
  title: string;
  location?: string;
  start_date: string;
  end_date?: string;
  is_current: boolean;
  raw_description?: string;
  processed_metadata?: ProcessedMetadata;
  is_processed: boolean;
  bullets: ExperienceBullet[];
  created_at: string;
  updated_at: string;
}

export interface ExperienceFormData {
  company: string;
  title: string;
  location?: string;
  start_date: string;
  end_date?: string;
  is_current: boolean;
  raw_description?: string;
}

// =============================================================================
// PROJECTS
// =============================================================================

export interface ProjectBullet {
  id: string;
  project_id: string;
  original_text: string;
  optimized_text?: string;
  action_verb?: string;
  has_placeholder: boolean;
  keywords: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  tech_stack: string[];
  url?: string;
  github_url?: string;
  start_date?: string;
  end_date?: string;
  is_processed: boolean;
  bullets: ProjectBullet[];
  created_at: string;
  updated_at: string;
}

// =============================================================================
// JOB DESCRIPTIONS
// =============================================================================

export interface ExtractedRequirements {
  required_skills: string[];
  preferred_skills: string[];
  years_experience?: number;
  education_requirements?: string[];
  responsibilities: string[];
  keywords: string[];
}

export interface JobDescription {
  id: string;
  user_id: string;
  company: string;
  title: string;
  location?: string;
  job_url?: string;
  raw_description: string;
  extracted_requirements?: ExtractedRequirements;
  is_analyzed: boolean;
  status: 'draft' | 'analyzing' | 'ready' | 'generated';
  created_at: string;
  updated_at: string;
}

export interface JobFormData {
  company: string;
  title: string;
  location?: string;
  job_url?: string;
  raw_description: string;
}

// =============================================================================
// GENERATION & GAP ANALYSIS
// =============================================================================

export interface MatchResult {
  id: string;
  title: string;
  company?: string;
  similarity_score: number;
  matched_keywords: string[];
}

export interface GapAnalysis {
  coverage_score: number;
  matched_skills: string[];
  missing_skills: string[];
  matched_experiences: MatchResult[];
  matched_projects: MatchResult[];
  recommendations: string[];
}

export interface TailoredContent {
  professional_summary: string;
  selected_experiences: {
    experience_id: string;
    bullet_ids: string[];
    relevance_score: number;
  }[];
  selected_projects: {
    project_id: string;
    bullet_ids: string[];
    relevance_score: number;
  }[];
  highlighted_skills: string[];
}

export interface GeneratedResume {
  id: string;
  user_id: string;
  job_id: string;
  version: number;
  is_latest: boolean;
  resume_json: Record<string, unknown>;
  gap_analysis?: GapAnalysis;
  latex_source?: string;
  pdf_file_path?: string;
  pdf_url?: string;
  created_at: string;
}

export interface GeneratedCoverLetter {
  id: string;
  user_id: string;
  job_id: string;
  resume_id?: string;
  content: string;
  tone: string;
  created_at: string;
}

export interface PipelineResult {
  gap_analysis: GapAnalysis;
  tailored_content: TailoredContent;
  resume: GeneratedResume;
  cover_letter?: GeneratedCoverLetter;
}

// =============================================================================
// API RESPONSES
// =============================================================================

export interface ApiError {
  detail: string;
  status_code?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

// =============================================================================
// UI STATE
// =============================================================================

export type LoadingState = 'idle' | 'loading' | 'success' | 'error';

export interface Toast {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  message: string;
  duration?: number;
}
