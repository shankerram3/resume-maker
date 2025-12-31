/**
 * Jobs Page - Manage Job Descriptions
 */
import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  Button,
  Input,
  Textarea,
  Modal,
  Badge,
  EmptyState,
  Skeleton,
} from '../components/ui';
import { jobService } from '../services/api';
import { useToast } from '../context/ToastContext';
import { useForm, useModal } from '../hooks';
import type { JobDescription, JobFormData } from '../types';

export function JobsPage() {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const { success, error: showError } = useToast();
  const addModal = useModal();
  const viewModal = useModal();
  const navigate = useNavigate();

  useEffect(() => {
    loadJobs();
  }, []);

  async function loadJobs() {
    try {
      const data = await jobService.getAll();
      setJobs(data);
    } catch (err) {
      showError('Failed to load jobs');
    } finally {
      setIsLoading(false);
    }
  }

  async function handleAnalyze(id: string) {
    setAnalyzingId(id);
    try {
      const updated = await jobService.analyze(id);
      setJobs((prev) => prev.map((j) => (j.id === id ? updated : j)));
      success('Job description analyzed');
    } catch (err) {
      showError('Failed to analyze job');
    } finally {
      setAnalyzingId(null);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Are you sure you want to delete this job?')) return;
    try {
      await jobService.delete(id);
      setJobs((prev) => prev.filter((j) => j.id !== id));
      success('Job deleted');
    } catch (err) {
      showError('Failed to delete job');
    }
  }

  function handleGenerate(job: JobDescription) {
    navigate(`/generate?job=${job.id}`);
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[...Array(3)].map((_, i) => (
          <Card key={i}>
            <Skeleton className="h-5 w-48 mb-2" />
            <Skeleton className="h-4 w-32" />
          </Card>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-500">
            Add job descriptions to generate tailored resumes.
          </p>
        </div>
        <Button onClick={() => addModal.open()}>+ Add Job</Button>
      </div>

      {/* Jobs List */}
      {jobs.length === 0 ? (
        <Card>
          <EmptyState
            title="No jobs yet"
            description="Add a job description to start tailoring your resume."
            icon={<DocumentIcon className="w-12 h-12" />}
            action={
              <Button onClick={() => addModal.open()}>Add your first job</Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-4">
          {jobs.map((job) => (
            <JobCard
              key={job.id}
              job={job}
              isAnalyzing={analyzingId === job.id}
              onAnalyze={() => handleAnalyze(job.id)}
              onView={() => viewModal.open(job)}
              onGenerate={() => handleGenerate(job)}
              onDelete={() => handleDelete(job.id)}
            />
          ))}
        </div>
      )}

      {/* Add Modal */}
      <AddJobModal
        isOpen={addModal.isOpen}
        onClose={addModal.close}
        onSuccess={() => {
          addModal.close();
          loadJobs();
        }}
      />

      {/* View Modal */}
      <ViewJobModal
        isOpen={viewModal.isOpen}
        onClose={viewModal.close}
        job={viewModal.data as JobDescription}
      />
    </div>
  );
}

// =============================================================================
// JOB CARD
// =============================================================================

interface JobCardProps {
  job: JobDescription;
  isAnalyzing: boolean;
  onAnalyze: () => void;
  onView: () => void;
  onGenerate: () => void;
  onDelete: () => void;
}

function JobCard({ job, isAnalyzing, onAnalyze, onView, onGenerate, onDelete }: JobCardProps) {
  const formatDate = (date: string) => {
    return new Date(date).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };

  const statusColors = {
    draft: 'default',
    analyzing: 'warning',
    ready: 'info',
    generated: 'success',
  } as const;

  return (
    <Card>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h3 className="font-semibold text-slate-900">{job.title}</h3>
            <Badge variant={statusColors[job.status]}>{job.status}</Badge>
          </div>
          <p className="text-slate-600 mt-1">{job.company}</p>
          <div className="flex items-center gap-4 mt-2 text-sm text-slate-500">
            {job.location && <span>{job.location}</span>}
            <span>Added {formatDate(job.created_at)}</span>
          </div>

          {/* Extracted Requirements Preview */}
          {job.extracted_requirements && (
            <div className="mt-3 flex flex-wrap gap-2">
              {job.extracted_requirements.required_skills?.slice(0, 6).map((skill) => (
                <Badge key={skill} variant="info">
                  {skill}
                </Badge>
              ))}
              {job.extracted_requirements.required_skills?.length > 6 && (
                <Badge variant="default">
                  +{job.extracted_requirements.required_skills.length - 6} more
                </Badge>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={onView}>
            View
          </Button>
          {!job.is_analyzed && (
            <Button
              variant="outline"
              size="sm"
              onClick={onAnalyze}
              isLoading={isAnalyzing}
            >
              Analyze
            </Button>
          )}
          {job.is_analyzed && (
            <Button size="sm" onClick={onGenerate}>
              Generate Resume
            </Button>
          )}
          <Button variant="ghost" size="sm" onClick={onDelete}>
            Delete
          </Button>
        </div>
      </div>
    </Card>
  );
}

// =============================================================================
// ADD JOB MODAL
// =============================================================================

interface AddJobModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

function AddJobModal({ isOpen, onClose, onSuccess }: AddJobModalProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const { success, error: showError } = useToast();

  const initialValues: JobFormData = useMemo(() => ({
    company: '',
    title: '',
    location: '',
    job_url: '',
    raw_description: '',
  }), []);

  const { values, handleChange, setFieldValue, reset } = useForm(initialValues);

  useEffect(() => {
    if (isOpen) {
      reset(initialValues);
    }
  }, [isOpen, initialValues, reset]);

  async function handleParseUrl() {
    if (!values.job_url) return;
    setIsParsing(true);
    try {
      const parsed = await jobService.parseFromUrl(values.job_url);
      if (parsed.company) setFieldValue('company', parsed.company);
      if (parsed.title) setFieldValue('title', parsed.title);
      if (parsed.raw_description) setFieldValue('raw_description', parsed.raw_description);
      success('Job posting parsed');
    } catch (err) {
      showError('Failed to parse URL. Please paste the job description manually.');
    } finally {
      setIsParsing(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await jobService.create(values);
      success('Job added');
      onSuccess();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Failed to add job');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add Job Description" size="lg">
      <form onSubmit={handleSubmit} className="space-y-4">
        {/* URL Parser */}
        <div className="flex gap-2">
          <Input
            label="Job URL (optional)"
            value={values.job_url}
            onChange={handleChange('job_url')}
            placeholder="https://..."
            className="flex-1"
          />
          <Button
            type="button"
            variant="outline"
            onClick={handleParseUrl}
            isLoading={isParsing}
            disabled={!values.job_url}
            className="mt-6"
          >
            Parse
          </Button>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Company"
            value={values.company}
            onChange={handleChange('company')}
            required
          />
          <Input
            label="Job Title"
            value={values.title}
            onChange={handleChange('title')}
            required
          />
        </div>

        <Input
          label="Location"
          value={values.location}
          onChange={handleChange('location')}
          placeholder="City, State or Remote"
        />

        <Textarea
          label="Job Description"
          value={values.raw_description}
          onChange={handleChange('raw_description')}
          rows={10}
          required
          placeholder="Paste the full job description here..."
          helperText="Include all requirements, responsibilities, and qualifications."
        />

        <div className="flex justify-end gap-3 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" isLoading={isSubmitting}>
            Add Job
          </Button>
        </div>
      </form>
    </Modal>
  );
}

// =============================================================================
// VIEW JOB MODAL
// =============================================================================

interface ViewJobModalProps {
  isOpen: boolean;
  onClose: () => void;
  job: JobDescription | null;
}

function ViewJobModal({ isOpen, onClose, job }: ViewJobModalProps) {
  if (!job) return null;

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={job.title} size="xl">
      <div className="space-y-4">
        <div className="flex items-center gap-4 text-sm text-slate-500">
          <span className="font-medium text-slate-900">{job.company}</span>
          {job.location && <span>• {job.location}</span>}
        </div>

        {job.job_url && (
          <a
            href={job.job_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-blue-600 hover:underline text-sm"
          >
            View original posting →
          </a>
        )}

        {/* Extracted Requirements */}
        {job.extracted_requirements && (
          <div className="space-y-4 p-4 bg-slate-50 rounded-lg">
            <h4 className="font-medium text-slate-900">Extracted Requirements</h4>

            {job.extracted_requirements.required_skills?.length > 0 && (
              <div>
                <p className="text-sm font-medium text-slate-700 mb-2">Required Skills</p>
                <div className="flex flex-wrap gap-2">
                  {job.extracted_requirements.required_skills.map((skill) => (
                    <Badge key={skill} variant="error">
                      {skill}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {job.extracted_requirements.preferred_skills?.length > 0 && (
              <div>
                <p className="text-sm font-medium text-slate-700 mb-2">Preferred Skills</p>
                <div className="flex flex-wrap gap-2">
                  {job.extracted_requirements.preferred_skills.map((skill) => (
                    <Badge key={skill} variant="info">
                      {skill}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {job.extracted_requirements.years_experience && (
              <p className="text-sm text-slate-600">
                <span className="font-medium">Experience:</span>{' '}
                {job.extracted_requirements.years_experience}+ years
              </p>
            )}
          </div>
        )}

        {/* Raw Description */}
        <div>
          <h4 className="font-medium text-slate-900 mb-2">Full Description</h4>
          <div className="prose prose-sm max-w-none max-h-96 overflow-y-auto p-4 bg-slate-50 rounded-lg">
            <pre className="whitespace-pre-wrap font-sans text-slate-700">
              {job.raw_description}
            </pre>
          </div>
        </div>
      </div>
    </Modal>
  );
}

// Icons
function DocumentIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
      />
    </svg>
  );
}

export default JobsPage;
