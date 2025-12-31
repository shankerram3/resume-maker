/**
 * Dashboard Page
 */
import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardTitle, Progress, Button, Skeleton, Badge } from '../components/ui';
import { profileService, experienceService, jobService, projectService } from '../services/api';
import type { Profile, Experience, JobDescription, Project } from '../types';

interface DashboardStats {
  profileComplete: number;
  experienceCount: number;
  bulletCount: number;
  projectCount: number;
  jobCount: number;
  resumeCount: number;
}

export function DashboardPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [experiences, setExperiences] = useState<Experience[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [profileData, experienceData, projectData, jobData] = await Promise.all([
          profileService.getProfile(),
          experienceService.getAll(),
          projectService.getAll(),
          jobService.getAll(),
        ]);
        setProfile(profileData);
        setExperiences(experienceData);
        setProjects(projectData);
        setJobs(jobData);
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
      } finally {
        setIsLoading(false);
      }
    }
    loadData();
  }, []);

  const calculateProfileCompletion = (): number => {
    if (!profile) return 0;
    const fields = ['full_name', 'headline', 'email', 'phone', 'location', 'linkedin_url', 'github_url', 'summary'];
    const filled = fields.filter((f) => profile[f as keyof Profile]).length;
    return Math.round((filled / fields.length) * 100);
  };

  const stats: DashboardStats = {
    profileComplete: calculateProfileCompletion(),
    experienceCount: experiences.length,
    bulletCount: experiences.reduce((acc, exp) => acc + (exp.bullets?.length || 0), 0),
    projectCount: projects.length,
    jobCount: jobs.length,
    resumeCount: jobs.filter((j) => j.status === 'generated').length,
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <Card key={i}>
              <Skeleton className="h-4 w-24 mb-2" />
              <Skeleton className="h-8 w-16" />
            </Card>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl p-6 text-white">
        <h2 className="text-2xl font-bold mb-2">
          {profile?.full_name ? `Welcome back, ${profile.full_name.split(' ')[0]}!` : 'Welcome to Resume Engine!'}
        </h2>
        <p className="text-blue-100">
          {stats.profileComplete < 100
            ? 'Complete your profile to generate better tailored resumes.'
            : 'Your profile is complete. Start adding job descriptions to generate tailored resumes.'}
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Profile Completion"
          value={`${stats.profileComplete}%`}
          subtitle={stats.profileComplete === 100 ? 'Complete' : 'In progress'}
          icon={<UserIcon />}
          color="blue"
        >
          <Progress value={stats.profileComplete} color={stats.profileComplete === 100 ? 'green' : 'blue'} />
        </StatCard>

        <StatCard
          title="Experiences"
          value={stats.experienceCount}
          subtitle={`${stats.bulletCount} bullet points`}
          icon={<BriefcaseIcon />}
          color="purple"
        />

        <StatCard
          title="Projects"
          value={stats.projectCount}
          subtitle="Showcased projects"
          icon={<FolderIcon />}
          color="indigo"
        />

        <StatCard
          title="Job Descriptions"
          value={stats.jobCount}
          subtitle="Target positions"
          icon={<DocumentIcon />}
          color="orange"
        />

        <StatCard
          title="Resumes Generated"
          value={stats.resumeCount}
          subtitle="Tailored resumes"
          icon={<SparklesIcon />}
          color="green"
        />
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Getting Started */}
        <Card>
          <CardTitle>Quick Actions</CardTitle>
          <div className="mt-4 space-y-3">
            <ActionItem
              title="Complete Your Profile"
              description="Add your contact info, education, and skills"
              href="/profile"
              completed={stats.profileComplete === 100}
            />
            <ActionItem
              title="Add Work Experience"
              description="Import your work history and achievements"
              href="/experiences"
              completed={stats.experienceCount > 0}
            />
            <ActionItem
              title="Add a Job Description"
              description="Paste a job posting to target"
              href="/jobs"
              completed={stats.jobCount > 0}
            />
            <ActionItem
              title="Generate a Resume"
              description="Create a tailored resume with AI"
              href="/generate"
              completed={stats.resumeCount > 0}
            />
          </div>
        </Card>

        {/* Recent Jobs */}
        <Card>
          <div className="flex items-center justify-between mb-4">
            <CardTitle>Recent Jobs</CardTitle>
            <Link to="/jobs">
              <Button variant="ghost" size="sm">View all</Button>
            </Link>
          </div>
          
          {jobs.length === 0 ? (
            <div className="text-center py-8">
              <DocumentIcon className="mx-auto h-12 w-12 text-slate-300" />
              <p className="mt-2 text-sm text-slate-500">No job descriptions yet</p>
              <Link to="/jobs">
                <Button variant="outline" size="sm" className="mt-3">
                  Add your first job
                </Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {jobs.slice(0, 5).map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
                >
                  <div>
                    <p className="font-medium text-slate-900">{job.title}</p>
                    <p className="text-sm text-slate-500">{job.company}</p>
                  </div>
                  <Badge
                    variant={
                      job.status === 'generated'
                        ? 'success'
                        : job.status === 'ready'
                        ? 'info'
                        : 'default'
                    }
                  >
                    {job.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

// =============================================================================
// HELPER COMPONENTS
// =============================================================================

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle: string;
  icon: React.ReactNode;
  color: 'blue' | 'purple' | 'indigo' | 'orange' | 'green';
  children?: React.ReactNode;
}

function StatCard({ title, value, subtitle, icon, color, children }: StatCardProps) {
  const colors = {
    blue: 'bg-blue-100 text-blue-600',
    purple: 'bg-purple-100 text-purple-600',
    indigo: 'bg-indigo-100 text-indigo-600',
    orange: 'bg-orange-100 text-orange-600',
    green: 'bg-green-100 text-green-600',
  };

  return (
    <Card>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500">{title}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{value}</p>
          <p className="text-sm text-slate-500 mt-1">{subtitle}</p>
        </div>
        <div className={`p-2 rounded-lg ${colors[color]}`}>{icon}</div>
      </div>
      {children && <div className="mt-4">{children}</div>}
    </Card>
  );
}

interface ActionItemProps {
  title: string;
  description: string;
  href: string;
  completed: boolean;
}

function ActionItem({ title, description, href, completed }: ActionItemProps) {
  return (
    <Link
      to={href}
      className={`flex items-center gap-4 p-3 rounded-lg border transition-colors ${
        completed
          ? 'border-green-200 bg-green-50'
          : 'border-slate-200 hover:border-blue-300 hover:bg-blue-50'
      }`}
    >
      <div
        className={`w-6 h-6 rounded-full flex items-center justify-center ${
          completed ? 'bg-green-500 text-white' : 'bg-slate-200 text-slate-400'
        }`}
      >
        {completed ? (
          <CheckIcon />
        ) : (
          <span className="text-xs font-medium">→</span>
        )}
      </div>
      <div className="flex-1">
        <p className={`font-medium ${completed ? 'text-green-700' : 'text-slate-900'}`}>
          {title}
        </p>
        <p className="text-sm text-slate-500">{description}</p>
      </div>
    </Link>
  );
}

// Icons
function UserIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
    </svg>
  );
}

function BriefcaseIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  );
}

function FolderIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
    </svg>
  );
}

function DocumentIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  );
}

function SparklesIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
    </svg>
  );
}

function CheckIcon({ className = 'w-4 h-4' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
    </svg>
  );
}

export default DashboardPage;
