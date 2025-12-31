/**
 * Generate Page - Resume Generation Workflow
 */
import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Card,
  CardTitle,
  CardDescription,
  Button,
  Progress,
  Badge,
  Select,
  Skeleton,
  EmptyState,
} from '../components/ui';
import { generateService, jobService, API_BASE, api } from '../services/api';
import { useToast } from '../context/ToastContext';
import type { JobDescription, GapAnalysis, TailoredContent, GeneratedResume } from '../types';

type Step = 'select' | 'analyze' | 'review' | 'generate' | 'complete';

export function GeneratePage() {
  const [searchParams] = useSearchParams();
  const preselectedJobId = searchParams.get('job');

  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>(preselectedJobId || '');
  const [currentStep, setCurrentStep] = useState<Step>('select');
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);

  // Generation state
  const [gapAnalysis, setGapAnalysis] = useState<GapAnalysis | null>(null);
  const [tailoredContent, setTailoredContent] = useState<TailoredContent | null>(null);
  const [generatedResume, setGeneratedResume] = useState<GeneratedResume | null>(null);

  const { success, error: showError } = useToast();

  useEffect(() => {
    loadJobs();
  }, []);

  useEffect(() => {
    if (preselectedJobId && jobs.length > 0) {
      const job = jobs.find((j) => j.id === preselectedJobId);
      if (job?.is_analyzed) {
        setSelectedJobId(preselectedJobId);
        setCurrentStep('analyze');
      }
    }
  }, [preselectedJobId, jobs]);

  async function loadJobs() {
    try {
      const data = await jobService.getAll();
      setJobs(data.filter((j) => j.is_analyzed));
    } catch (err) {
      showError('Failed to load jobs');
    } finally {
      setIsLoading(false);
    }
  }

  async function handleAnalyze() {
    if (!selectedJobId) return;
    setIsProcessing(true);
    try {
      const analysis = await generateService.analyzeGap(selectedJobId);
      setGapAnalysis(analysis);
      setCurrentStep('review');
    } catch (err) {
      showError('Failed to analyze gap');
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleTailor() {
    if (!selectedJobId) return;
    setIsProcessing(true);
    try {
      const content = await generateService.selectContent(selectedJobId);
      setTailoredContent(content);
      setCurrentStep('generate');
    } catch (err) {
      showError('Failed to tailor content');
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleGenerate() {
    if (!selectedJobId) return;
    setIsProcessing(true);
    try {
      const resume = await generateService.generateResume(selectedJobId, {
        tailored_content: tailoredContent || undefined,
      });
      setGeneratedResume(resume);
      setCurrentStep('complete');
      success('Resume generated successfully!');
    } catch (err) {
      showError('Failed to generate resume');
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleDownload() {
    if (!generatedResume) return;
    try {
      const blob = await generateService.downloadPdf(generatedResume.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `resume-${generatedResume.id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showError('Failed to download PDF');
    }
  }

  function handleReset() {
    setCurrentStep('select');
    setSelectedJobId('');
    setGapAnalysis(null);
    setTailoredContent(null);
    setGeneratedResume(null);
  }

  const selectedJob = jobs.find((j) => j.id === selectedJobId);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24 w-full rounded-xl" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Progress Steps */}
      <StepIndicator currentStep={currentStep} />

      {/* Step Content */}
      {currentStep === 'select' && (
        <SelectJobStep
          jobs={jobs}
          selectedJobId={selectedJobId}
          onSelect={setSelectedJobId}
          onNext={() => setCurrentStep('analyze')}
        />
      )}

      {currentStep === 'analyze' && selectedJob && (
        <AnalyzeStep
          job={selectedJob}
          isProcessing={isProcessing}
          onAnalyze={handleAnalyze}
          onBack={() => setCurrentStep('select')}
        />
      )}

      {currentStep === 'review' && gapAnalysis && selectedJob && (
        <ReviewStep
          gapAnalysis={gapAnalysis}
          isProcessing={isProcessing}
          onTailor={handleTailor}
          onBack={() => setCurrentStep('analyze')}
        />
      )}

      {currentStep === 'generate' && tailoredContent && selectedJob && (
        <GenerateStep
          tailoredContent={tailoredContent}
          isProcessing={isProcessing}
          onGenerate={handleGenerate}
          onBack={() => setCurrentStep('review')}
        />
      )}

      {currentStep === 'complete' && generatedResume && selectedJob && (
        <CompleteStep
          job={selectedJob}
          resume={generatedResume}
          gapAnalysis={gapAnalysis}
          onDownload={handleDownload}
          onReset={handleReset}
        />
      )}
    </div>
  );
}

// =============================================================================
// STEP INDICATOR
// =============================================================================

function StepIndicator({ currentStep }: { currentStep: Step }) {
  const steps = [
    { id: 'select', label: 'Select Job' },
    { id: 'analyze', label: 'Analyze' },
    { id: 'review', label: 'Review Gap' },
    { id: 'generate', label: 'Generate' },
    { id: 'complete', label: 'Complete' },
  ];

  const currentIndex = steps.findIndex((s) => s.id === currentStep);

  return (
    <div className="flex items-center justify-between">
      {steps.map((step, index) => (
        <React.Fragment key={step.id}>
          <div className="flex items-center">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
                index < currentIndex
                  ? 'bg-green-500 text-white'
                  : index === currentIndex
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-200 text-slate-500'
              }`}
            >
              {index < currentIndex ? '✓' : index + 1}
            </div>
            <span
              className={`ml-2 text-sm hidden sm:inline ${
                index === currentIndex ? 'font-medium text-slate-900' : 'text-slate-500'
              }`}
            >
              {step.label}
            </span>
          </div>
          {index < steps.length - 1 && (
            <div
              className={`flex-1 h-0.5 mx-4 ${
                index < currentIndex ? 'bg-green-500' : 'bg-slate-200'
              }`}
            />
          )}
        </React.Fragment>
      ))}
    </div>
  );
}

// =============================================================================
// SELECT JOB STEP
// =============================================================================

interface SelectJobStepProps {
  jobs: JobDescription[];
  selectedJobId: string;
  onSelect: (id: string) => void;
  onNext: () => void;
}

function SelectJobStep({ jobs, selectedJobId, onSelect, onNext }: SelectJobStepProps) {
  if (jobs.length === 0) {
    return (
      <Card>
        <EmptyState
          title="No analyzed jobs"
          description="You need to add and analyze a job description before generating a resume."
          action={
            <Button onClick={() => window.location.href = '/jobs'}>
              Add Job Description
            </Button>
          }
        />
      </Card>
    );
  }

  return (
    <Card>
      <CardTitle>Select Target Job</CardTitle>
      <CardDescription>
        Choose the job you want to tailor your resume for.
      </CardDescription>

      <div className="mt-6 space-y-4">
        <Select
          label="Job Position"
          value={selectedJobId}
          onChange={(e) => onSelect(e.target.value)}
          options={[
            { value: '', label: 'Select a job...' },
            ...jobs.map((j) => ({
              value: j.id,
              label: `${j.title} at ${j.company}`,
            })),
          ]}
        />

        {selectedJobId && (
          <div className="p-4 bg-slate-50 rounded-lg">
            {(() => {
              const job = jobs.find((j) => j.id === selectedJobId);
              if (!job) return null;
              return (
                <div>
                  <p className="font-medium text-slate-900">{job.title}</p>
                  <p className="text-slate-600">{job.company}</p>
                  {job.extracted_requirements && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {job.extracted_requirements.required_skills?.slice(0, 5).map((skill) => (
                        <Badge key={skill} variant="info">
                          {skill}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              );
            })()}
          </div>
        )}

        <div className="flex justify-end">
          <Button onClick={onNext} disabled={!selectedJobId}>
            Continue
          </Button>
        </div>
      </div>
    </Card>
  );
}

// =============================================================================
// ANALYZE STEP
// =============================================================================

interface AnalyzeStepProps {
  job: JobDescription;
  isProcessing: boolean;
  onAnalyze: () => void;
  onBack: () => void;
}

function AnalyzeStep({ job, isProcessing, onAnalyze, onBack }: AnalyzeStepProps) {
  return (
    <Card>
      <CardTitle>Analyze Your Fit</CardTitle>
      <CardDescription>
        AI will compare your experience with the job requirements to identify matches and gaps.
      </CardDescription>

      <div className="mt-6 p-4 bg-slate-50 rounded-lg">
        <p className="font-medium text-slate-900">{job.title}</p>
        <p className="text-slate-600">{job.company}</p>
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={onBack}>
          Back
        </Button>
        <Button onClick={onAnalyze} isLoading={isProcessing}>
          Analyze Fit
        </Button>
      </div>
    </Card>
  );
}

// =============================================================================
// REVIEW STEP
// =============================================================================

interface ReviewStepProps {
  gapAnalysis: GapAnalysis;
  isProcessing: boolean;
  onTailor: () => void;
  onBack: () => void;
}

function ReviewStep({ gapAnalysis, isProcessing, onTailor, onBack }: ReviewStepProps) {
  const coverageColor =
    gapAnalysis.coverage_score >= 80
      ? 'green'
      : gapAnalysis.coverage_score >= 60
      ? 'yellow'
      : 'red';

  return (
    <Card>
      <CardTitle>Gap Analysis Results</CardTitle>
      <CardDescription>
        Review how well your experience matches the job requirements.
      </CardDescription>

      <div className="mt-6 space-y-6">
        {/* Coverage Score */}
        <div className="p-4 bg-slate-50 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="font-medium text-slate-900">Coverage Score</span>
            <span className="text-2xl font-bold text-slate-900">
              {gapAnalysis.coverage_score}%
            </span>
          </div>
          <Progress value={gapAnalysis.coverage_score} color={coverageColor} />
        </div>

        {/* Matched Skills */}
        {gapAnalysis.matched_skills.length > 0 && (
          <div>
            <h4 className="font-medium text-slate-900 mb-2">
              ✓ Matched Skills ({gapAnalysis.matched_skills.length})
            </h4>
            <div className="flex flex-wrap gap-2">
              {gapAnalysis.matched_skills.map((skill) => (
                <Badge key={skill} variant="success">
                  {skill}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {/* Missing Skills */}
        {gapAnalysis.missing_skills.length > 0 && (
          <div>
            <h4 className="font-medium text-slate-900 mb-2">
              ✗ Skills to Highlight ({gapAnalysis.missing_skills.length})
            </h4>
            <div className="flex flex-wrap gap-2">
              {gapAnalysis.missing_skills.map((skill) => (
                <Badge key={skill} variant="error">
                  {skill}
                </Badge>
              ))}
            </div>
            <p className="text-sm text-slate-500 mt-2">
              Consider adding relevant experience or projects that demonstrate these skills.
            </p>
          </div>
        )}

        {/* Recommendations */}
        {gapAnalysis.recommendations.length > 0 && (
          <div>
            <h4 className="font-medium text-slate-900 mb-2">Recommendations</h4>
            <ul className="space-y-2">
              {gapAnalysis.recommendations.map((rec, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-slate-600">
                  <span className="text-blue-500">→</span>
                  {rec}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={onBack}>
          Back
        </Button>
        <Button onClick={onTailor} isLoading={isProcessing}>
          Tailor Content
        </Button>
      </div>
    </Card>
  );
}

// =============================================================================
// GENERATE STEP
// =============================================================================

interface GenerateStepProps {
  tailoredContent: TailoredContent;
  isProcessing: boolean;
  onGenerate: () => void;
  onBack: () => void;
}

function GenerateStep({ tailoredContent, isProcessing, onGenerate, onBack }: GenerateStepProps) {
  return (
    <Card>
      <CardTitle>Ready to Generate</CardTitle>
      <CardDescription>
        Review the tailored content and generate your resume.
      </CardDescription>

      <div className="mt-6 space-y-6">
        {/* Professional Summary Preview */}
        <div>
          <h4 className="font-medium text-slate-900 mb-2">Professional Summary</h4>
          <p className="text-slate-600 bg-slate-50 p-4 rounded-lg">
            {tailoredContent.professional_summary}
          </p>
        </div>

        {/* Selected Content Stats */}
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <p className="text-2xl font-bold text-slate-900">
              {tailoredContent.selected_experiences.length}
            </p>
            <p className="text-sm text-slate-500">Experiences</p>
          </div>
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <p className="text-2xl font-bold text-slate-900">
              {tailoredContent.selected_projects.length}
            </p>
            <p className="text-sm text-slate-500">Projects</p>
          </div>
          <div className="text-center p-4 bg-slate-50 rounded-lg">
            <p className="text-2xl font-bold text-slate-900">
              {tailoredContent.highlighted_skills.length}
            </p>
            <p className="text-sm text-slate-500">Skills</p>
          </div>
        </div>

        {/* Highlighted Skills */}
        {tailoredContent.highlighted_skills.length > 0 && (
          <div>
            <h4 className="font-medium text-slate-900 mb-2">Highlighted Skills</h4>
            <div className="flex flex-wrap gap-2">
              {tailoredContent.highlighted_skills.map((skill) => (
                <Badge key={skill} variant="info">
                  {skill}
                </Badge>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={onBack}>
          Back
        </Button>
        <Button onClick={onGenerate} isLoading={isProcessing}>
          Generate Resume
        </Button>
      </div>
    </Card>
  );
}

// =============================================================================
// COMPLETE STEP
// =============================================================================

interface CompleteStepProps {
  job: JobDescription;
  resume: GeneratedResume;
  gapAnalysis: GapAnalysis | null;
  onDownload: () => void;
  onReset: () => void;
}

function CompleteStep({ job, resume, gapAnalysis, onDownload, onReset }: CompleteStepProps) {
  const baseHost = API_BASE.replace(/\/api\/?$/, '');
  const pdfUrl = resume.pdf_url
    ? `${baseHost}${resume.pdf_url.startsWith('/') ? resume.pdf_url : `/${resume.pdf_url}`}`
    : null;
  const [blobUrl, setBlobUrl] = React.useState<string | null>(null);

  React.useEffect(() => {
    let revoked = false;
    async function loadPdf() {
      if (!pdfUrl) {
        setBlobUrl(null);
        return;
      }
      try {
        const headers: Record<string, string> = {};
        const token = api.getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;
        const res = await fetch(pdfUrl, { headers });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        if (!revoked) setBlobUrl(url);
      } catch (e) {
        if (!revoked) setBlobUrl(null);
      }
    }
    loadPdf();
    return () => {
      revoked = true;
      if (blobUrl) URL.revokeObjectURL(blobUrl);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pdfUrl]);
  return (
    <Card>
      <div className="text-center">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <CardTitle>Resume Generated!</CardTitle>
        <CardDescription>
          Your tailored resume for {job.title} at {job.company} is ready.
        </CardDescription>
      </div>

      <div className="mt-6 space-y-4">
        {/* Stats */}
        <div className="grid grid-cols-2 gap-4">
          <div className="p-4 bg-slate-50 rounded-lg text-center">
            <p className="text-2xl font-bold text-slate-900">
              {gapAnalysis?.coverage_score || '-'}%
            </p>
            <p className="text-sm text-slate-500">Match Score</p>
          </div>
          <div className="p-4 bg-slate-50 rounded-lg text-center">
            <p className="text-2xl font-bold text-slate-900">v{resume.version}</p>
            <p className="text-sm text-slate-500">Version</p>
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-col sm:flex-row gap-3">
          <Button onClick={onDownload} className="flex-1">
            Download PDF
          </Button>
          {pdfUrl && (
            <a
              href={pdfUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="flex-1"
            >
              <Button variant="outline" className="w-full">Preview PDF</Button>
            </a>
          )}
          <Button variant="outline" onClick={onReset} className="flex-1">
            Generate Another
          </Button>
        </div>

        {pdfUrl && (
          <div className="mt-4 h-[600px] border border-slate-200 rounded-lg overflow-hidden">
            {blobUrl ? (
              <object
                key={blobUrl}
                data={blobUrl}
                type="application/pdf"
                className="w-full h-full"
              >
                <div className="p-4 text-center text-slate-500">
                  Unable to load preview.{' '}
                  <a href={pdfUrl} target="_blank" rel="noopener noreferrer" className="underline">
                    Open PDF
                  </a>
                </div>
              </object>
            ) : (
              <div className="p-4 text-center text-slate-500">
                Loading preview...{' '}
                <a href={pdfUrl} target="_blank" rel="noopener noreferrer" className="underline">
                  Open PDF
                </a>
              </div>
            )}
          </div>
        )}
      </div>
    </Card>
  );
}

export default GeneratePage;
