/**
 * Profile Page
 */
import React, { useState, useEffect } from 'react';
import {
  Card,
  Button,
  Input,
  Textarea,
  Tabs,
  Badge,
  Skeleton,
} from '../components/ui';
import { profileService } from '../services/api';
import { useToast } from '../context/ToastContext';
import type { Profile, ProfileFormData, Education, Skill, Achievement } from '../types';

export function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [education, setEducation] = useState<Education[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [achievements, setAchievements] = useState<Achievement[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [profileData, educationData, skillsData, achievementsData] = await Promise.all([
        profileService.getProfile(),
        profileService.getEducation(),
        profileService.getSkills(),
        profileService.getAchievements(),
      ]);
      setProfile(profileData);
      setEducation(educationData);
      setSkills(skillsData);
      setAchievements(achievementsData);
    } catch (err) {
      console.error('Failed to load profile data:', err);
    } finally {
      setIsLoading(false);
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-64 w-full rounded-xl" />
        <Skeleton className="h-48 w-full rounded-xl" />
      </div>
    );
  }

  const tabs = [
    {
      id: 'personal',
      label: 'Personal Info',
      content: (
        <PersonalInfoTab
          profile={profile}
          onUpdate={(p) => setProfile(p)}
        />
      ),
    },
    {
      id: 'education',
      label: 'Education',
      content: (
        <EducationTab
          education={education}
          onUpdate={loadData}
        />
      ),
    },
    {
      id: 'skills',
      label: 'Skills',
      content: (
        <SkillsTab
          skills={skills}
          onUpdate={loadData}
        />
      ),
    },
    {
      id: 'achievements',
      label: 'Achievements',
      content: (
        <AchievementsTab
          achievements={achievements}
          onUpdate={loadData}
        />
      ),
    },
  ];

  return (
    <div className="max-w-3xl mx-auto">
      <Card>
        <Tabs tabs={tabs} />
      </Card>
    </div>
  );
}

// =============================================================================
// PERSONAL INFO TAB
// =============================================================================

interface PersonalInfoTabProps {
  profile: Profile | null;
  onUpdate: (profile: Profile) => void;
}

function PersonalInfoTab({ profile, onUpdate }: PersonalInfoTabProps) {
  const [isEditing, setIsEditing] = useState(!profile);
  const [isSaving, setIsSaving] = useState(false);
  const { success, error: showError } = useToast();

  const [formData, setFormData] = useState<ProfileFormData>({
    full_name: profile?.full_name || '',
    headline: profile?.headline || '',
    email: profile?.email || '',
    phone: profile?.phone || '',
    location: profile?.location || '',
    linkedin_url: profile?.linkedin_url || '',
    github_url: profile?.github_url || '',
    portfolio_url: profile?.portfolio_url || '',
    summary: profile?.summary || '',
  });

  const handleChange = (field: keyof ProfileFormData) => (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>
  ) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
  };

  async function handleSave() {
    setIsSaving(true);
    try {
      let updatedProfile: Profile;
      if (profile) {
        updatedProfile = await profileService.updateProfile(formData);
      } else {
        updatedProfile = await profileService.createProfile(formData);
      }
      onUpdate(updatedProfile);
      setIsEditing(false);
      success('Profile saved');
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Failed to save profile');
    } finally {
      setIsSaving(false);
    }
  }

  if (!isEditing && profile) {
    return (
      <div className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">{profile.full_name}</h2>
            {profile.headline && (
              <p className="text-slate-600 mt-1">{profile.headline}</p>
            )}
          </div>
          <Button variant="outline" onClick={() => setIsEditing(true)}>
            Edit
          </Button>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <InfoItem label="Email" value={profile.email} />
          <InfoItem label="Phone" value={profile.phone} />
          <InfoItem label="Location" value={profile.location} />
          <InfoItem label="LinkedIn" value={profile.linkedin_url} isLink />
          <InfoItem label="GitHub" value={profile.github_url} isLink />
          <InfoItem label="Portfolio" value={profile.portfolio_url} isLink />
        </div>

        {profile.summary && (
          <div>
            <h4 className="text-sm font-medium text-slate-500 mb-1">Summary</h4>
            <p className="text-slate-700">{profile.summary}</p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <Input
          label="Full Name"
          value={formData.full_name}
          onChange={handleChange('full_name')}
          required
        />
        <Input
          label="Headline"
          value={formData.headline}
          onChange={handleChange('headline')}
          placeholder="e.g., Senior Software Engineer"
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <Input
          label="Email"
          type="email"
          value={formData.email}
          onChange={handleChange('email')}
          required
        />
        <Input
          label="Phone"
          type="tel"
          value={formData.phone}
          onChange={handleChange('phone')}
        />
      </div>

      <Input
        label="Location"
        value={formData.location}
        onChange={handleChange('location')}
        placeholder="City, State"
      />

      <div className="grid grid-cols-3 gap-4">
        <Input
          label="LinkedIn"
          value={formData.linkedin_url}
          onChange={handleChange('linkedin_url')}
          placeholder="https://linkedin.com/in/..."
        />
        <Input
          label="GitHub"
          value={formData.github_url}
          onChange={handleChange('github_url')}
          placeholder="https://github.com/..."
        />
        <Input
          label="Portfolio"
          value={formData.portfolio_url}
          onChange={handleChange('portfolio_url')}
          placeholder="https://..."
        />
      </div>

      <Textarea
        label="Professional Summary"
        value={formData.summary}
        onChange={handleChange('summary')}
        rows={4}
        placeholder="A brief summary of your professional background..."
        helperText="This will be customized for each job application."
      />

      <div className="flex justify-end gap-3 pt-4">
        {profile && (
          <Button variant="outline" onClick={() => setIsEditing(false)}>
            Cancel
          </Button>
        )}
        <Button onClick={handleSave} isLoading={isSaving}>
          Save Profile
        </Button>
      </div>
    </div>
  );
}

function InfoItem({ label, value, isLink }: { label: string; value?: string; isLink?: boolean }) {
  if (!value) return null;
  return (
    <div>
      <h4 className="text-sm font-medium text-slate-500">{label}</h4>
      {isLink ? (
        <a
          href={value}
          target="_blank"
          rel="noopener noreferrer"
          className="text-blue-600 hover:underline"
        >
          {value}
        </a>
      ) : (
        <p className="text-slate-900">{value}</p>
      )}
    </div>
  );
}

// =============================================================================
// EDUCATION TAB
// =============================================================================

interface EducationTabProps {
  education: Education[];
  onUpdate: () => void;
}

function EducationTab({ education, onUpdate }: EducationTabProps) {
  const [isAdding, setIsAdding] = useState(false);
  const { success, error: showError } = useToast();

  async function handleDelete(id: string) {
    if (!confirm('Delete this education entry?')) return;
    try {
      await profileService.deleteEducation(id);
      onUpdate();
      success('Education deleted');
    } catch (err) {
      showError('Failed to delete');
    }
  }

  const formatDate = (date: string) => {
    return new Date(date).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h3 className="font-medium text-slate-900">Education History</h3>
        <Button size="sm" onClick={() => setIsAdding(true)}>
          + Add Education
        </Button>
      </div>

      {education.length === 0 && !isAdding && (
        <p className="text-slate-500 text-center py-8">
          No education entries yet. Add your degrees and certifications.
        </p>
      )}

      {isAdding && (
        <AddEducationForm
          onCancel={() => setIsAdding(false)}
          onSuccess={() => {
            setIsAdding(false);
            onUpdate();
          }}
        />
      )}

      <div className="space-y-4">
        {education.map((edu) => (
          <div
            key={edu.id}
            className="p-4 border border-slate-200 rounded-lg"
          >
            <div className="flex justify-between">
              <div>
                <h4 className="font-medium text-slate-900">{edu.degree}</h4>
                <p className="text-slate-600">{edu.institution}</p>
                <p className="text-sm text-slate-500">
                  {edu.field_of_study} • {formatDate(edu.start_date)} –{' '}
                  {edu.end_date ? formatDate(edu.end_date) : 'Present'}
                </p>
                {edu.gpa && <p className="text-sm text-slate-500">GPA: {edu.gpa}</p>}
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleDelete(edu.id)}
              >
                Delete
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function AddEducationForm({ onCancel, onSuccess }: { onCancel: () => void; onSuccess: () => void }) {
  const [isSaving, setIsSaving] = useState(false);
  const { success, error: showError } = useToast();
  const [formData, setFormData] = useState({
    institution: '',
    degree: '',
    field_of_study: '',
    start_date: '',
    end_date: '',
    gpa: '',
    honors: '',
  });

  const handleChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
  };

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    try {
      await profileService.addEducation({
        ...formData,
        gpa: formData.gpa ? parseFloat(formData.gpa) : undefined,
      } as any);
      success('Education added');
      onSuccess();
    } catch (err) {
      showError('Failed to add education');
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="p-4 border border-blue-200 bg-blue-50 rounded-lg space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <Input
          label="Institution"
          value={formData.institution}
          onChange={handleChange('institution')}
          required
        />
        <Input
          label="Degree"
          value={formData.degree}
          onChange={handleChange('degree')}
          placeholder="e.g., Bachelor of Science"
          required
        />
      </div>
      <Input
        label="Field of Study"
        value={formData.field_of_study}
        onChange={handleChange('field_of_study')}
        placeholder="e.g., Computer Science"
        required
      />
      <div className="grid grid-cols-3 gap-4">
        <Input
          label="Start Date"
          type="date"
          value={formData.start_date}
          onChange={handleChange('start_date')}
          required
        />
        <Input
          label="End Date"
          type="date"
          value={formData.end_date}
          onChange={handleChange('end_date')}
        />
        <Input
          label="GPA"
          type="number"
          step="0.01"
          value={formData.gpa}
          onChange={handleChange('gpa')}
          placeholder="3.8"
        />
      </div>
      <div className="flex justify-end gap-3">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" isLoading={isSaving}>
          Add Education
        </Button>
      </div>
    </form>
  );
}

// =============================================================================
// SKILLS TAB
// =============================================================================

interface SkillsTabProps {
  skills: Skill[];
  onUpdate: () => void;
}

function SkillsTab({ skills, onUpdate }: SkillsTabProps) {
  const [newSkill, setNewSkill] = useState('');
  const [newCategory, setNewCategory] = useState('Technical');
  const [isAdding, setIsAdding] = useState(false);
  const { success, error: showError } = useToast();

  const categories = ['Technical', 'Languages', 'Frameworks', 'Tools', 'Soft Skills', 'Other'];

  // Group skills by category
  const skillsByCategory = skills.reduce((acc, skill) => {
    const cat = skill.category || 'Other';
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(skill);
    return acc;
  }, {} as Record<string, Skill[]>);

  async function handleAddSkill() {
    if (!newSkill.trim()) return;
    setIsAdding(true);
    try {
      await profileService.addSkill({
        name: newSkill.trim(),
        category: newCategory,
      } as any);
      setNewSkill('');
      onUpdate();
      success('Skill added');
    } catch (err) {
      showError('Failed to add skill');
    } finally {
      setIsAdding(false);
    }
  }

  async function handleDeleteSkill(id: string) {
    try {
      await profileService.deleteSkill(id);
      onUpdate();
    } catch (err) {
      showError('Failed to delete skill');
    }
  }

  return (
    <div className="space-y-6">
      {/* Add Skill Form */}
      <div className="flex gap-3">
        <input
          type="text"
          value={newSkill}
          onChange={(e) => setNewSkill(e.target.value)}
          placeholder="Add a skill..."
          className="flex-1 px-3 py-2 border border-slate-300 rounded-lg"
          onKeyDown={(e) => e.key === 'Enter' && handleAddSkill()}
        />
        <select
          value={newCategory}
          onChange={(e) => setNewCategory(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg"
        >
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>
        <Button onClick={handleAddSkill} isLoading={isAdding} disabled={!newSkill.trim()}>
          Add
        </Button>
      </div>

      {/* Skills by Category */}
      {Object.entries(skillsByCategory).map(([category, categorySkills]) => (
        <div key={category}>
          <h4 className="text-sm font-medium text-slate-500 mb-2">{category}</h4>
          <div className="flex flex-wrap gap-2">
            {categorySkills.map((skill) => (
              <Badge
                key={skill.id}
                variant="info"
                className="group cursor-pointer"
              >
                {skill.name}
                <button
                  onClick={() => handleDeleteSkill(skill.id)}
                  className="ml-1 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  ×
                </button>
              </Badge>
            ))}
          </div>
        </div>
      ))}

      {skills.length === 0 && (
        <p className="text-slate-500 text-center py-8">
          No skills added yet. Add your technical and soft skills.
        </p>
      )}
    </div>
  );
}

// =============================================================================
// ACHIEVEMENTS TAB
// =============================================================================

interface AchievementsTabProps {
  achievements: Achievement[];
  onUpdate: () => void;
}

function AchievementsTab({ achievements, onUpdate }: AchievementsTabProps) {
  const [isAdding, setIsAdding] = useState(false);
  const { success, error: showError } = useToast();

  async function handleDelete(id: string) {
    if (!confirm('Delete this achievement?')) return;
    try {
      await profileService.deleteAchievement(id);
      success('Achievement removed');
      onUpdate();
    } catch (err) {
      showError('Failed to delete achievement');
    }
  }

  const formatDate = (date?: string) =>
    date ? new Date(date).toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : 'N/A';

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h3 className="font-medium text-slate-900">Achievements</h3>
        <Button size="sm" onClick={() => setIsAdding(true)}>
          + Add Achievement
        </Button>
      </div>

      {isAdding && (
        <AddAchievementForm
          onCancel={() => setIsAdding(false)}
          onSuccess={() => {
            setIsAdding(false);
            onUpdate();
          }}
        />
      )}

      {achievements.length === 0 && !isAdding && (
        <p className="text-slate-500 text-center py-6">
          No achievements yet. Add awards, honors, or notable accomplishments.
        </p>
      )}

      <div className="space-y-3">
        {achievements.map((ach) => (
          <div key={ach.id} className="border border-slate-200 rounded-lg p-4">
            <div className="flex justify-between items-start">
              <div>
                <h4 className="text-slate-900 font-medium">{ach.title}</h4>
                {ach.category && <p className="text-xs text-slate-500 uppercase tracking-wide">{ach.category}</p>}
                <p className="text-sm text-slate-600 mt-1">{ach.description}</p>
                <div className="text-xs text-slate-500 mt-1 space-x-3">
                  <span>{formatDate(ach.achieved_date)}</span>
                  {ach.url && (
                    <a className="text-blue-600 underline" href={ach.url} target="_blank" rel="noreferrer">
                      Link
                    </a>
                  )}
                </div>
              </div>
              <Button variant="ghost" size="sm" onClick={() => handleDelete(ach.id)}>
                Delete
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function AddAchievementForm({ onCancel, onSuccess }: { onCancel: () => void; onSuccess: () => void }) {
  const { success, error: showError } = useToast();
  const [isSaving, setIsSaving] = useState(false);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    achieved_date: '',
    category: '',
    url: '',
  });

  const handleChange = (field: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setFormData((prev) => ({ ...prev, [field]: e.target.value }));
  };

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    try {
      await profileService.addAchievement({
        ...formData,
        achieved_date: formData.achieved_date || undefined,
        category: formData.category || undefined,
        url: formData.url || undefined,
        description: formData.description || undefined,
      });
      success('Achievement added');
      onSuccess();
    } catch (err) {
      showError('Failed to add achievement');
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="p-4 border border-blue-200 bg-blue-50 rounded-lg space-y-3">
      <Input
        label="Title"
        value={formData.title}
        onChange={handleChange('title')}
        required
      />
      <Textarea
        label="Description"
        value={formData.description}
        onChange={handleChange('description')}
        placeholder="Briefly describe this achievement"
      />
      <div className="grid grid-cols-3 gap-3">
        <Input
          label="Date"
          type="date"
          value={formData.achieved_date}
          onChange={handleChange('achieved_date')}
        />
        <Input
          label="Category"
          value={formData.category}
          onChange={handleChange('category')}
          placeholder="Award, Publication, etc."
        />
        <Input
          label="Link"
          value={formData.url}
          onChange={handleChange('url')}
          placeholder="Optional URL"
        />
      </div>
      <div className="flex justify-end gap-3">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" isLoading={isSaving}>
          Save Achievement
        </Button>
      </div>
    </form>
  );
}

export default ProfilePage;
