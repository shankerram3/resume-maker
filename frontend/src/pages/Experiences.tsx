/**
 * Experiences Page
 */
import React, { useState, useEffect, useMemo } from 'react';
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
import { experienceService } from '../services/api';
import { useToast } from '../context/ToastContext';
import { useForm, useModal } from '../hooks';
import type { Experience, ExperienceFormData, ExperienceBullet } from '../types';

export function ExperiencesPage() {
  const [experiences, setExperiences] = useState<Experience[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const { success, error: showError } = useToast();
  const addModal = useModal();
  const editModal = useModal();

  useEffect(() => {
    loadExperiences();
  }, []);

  async function loadExperiences() {
    try {
      const data = await experienceService.getAll();
      setExperiences(data);
    } catch (err) {
      showError('Failed to load experiences');
    } finally {
      setIsLoading(false);
    }
  }

  async function handleProcess(id: string) {
    setProcessingId(id);
    try {
      const updated = await experienceService.process(id);
      setExperiences((prev) => prev.map((e) => (e.id === id ? updated : e)));
      success('Experience processed with AI');
    } catch (err) {
      showError('Failed to process experience');
    } finally {
      setProcessingId(null);
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Are you sure you want to delete this experience?')) return;
    try {
      await experienceService.delete(id);
      setExperiences((prev) => prev.filter((e) => e.id !== id));
      success('Experience deleted');
    } catch (err) {
      showError('Failed to delete experience');
    }
  }

  async function handleOptimizeBullets(id: string) {
    setProcessingId(id);
    try {
      await experienceService.optimizeBullets(id);
      await loadExperiences();
      success('Bullets optimized with AI');
    } catch (err) {
      showError('Failed to optimize bullets');
    } finally {
      setProcessingId(null);
    }
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[...Array(3)].map((_, i) => (
          <Card key={i}>
            <div className="flex gap-4">
              <Skeleton className="w-12 h-12 rounded" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-5 w-48" />
                <Skeleton className="h-4 w-32" />
              </div>
            </div>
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
            Add your work history and achievements. AI will help optimize your bullet points.
          </p>
        </div>
        <Button onClick={() => addModal.open()}>+ Add Experience</Button>
      </div>

      {/* Experience List */}
      {experiences.length === 0 ? (
        <Card>
          <EmptyState
            title="No experiences yet"
            description="Add your work history to get started. AI will help you create powerful bullet points."
            icon={<BriefcaseIcon className="w-12 h-12" />}
            action={
              <Button onClick={() => addModal.open()}>Add your first experience</Button>
            }
          />
        </Card>
      ) : (
        <div className="space-y-4">
          {experiences.map((exp) => (
            <ExperienceCard
              key={exp.id}
              experience={exp}
              isProcessing={processingId === exp.id}
              onProcess={() => handleProcess(exp.id)}
              onOptimize={() => handleOptimizeBullets(exp.id)}
              onEdit={() => editModal.open(exp)}
              onDelete={() => handleDelete(exp.id)}
              onBulletsChange={loadExperiences}
            />
          ))}
        </div>
      )}

      {/* Add Modal */}
      <ExperienceModal
        isOpen={addModal.isOpen}
        onClose={addModal.close}
        onSuccess={() => {
          addModal.close();
          loadExperiences();
        }}
      />

      {/* Edit Modal */}
      <ExperienceModal
        isOpen={editModal.isOpen}
        onClose={editModal.close}
        experience={editModal.data as Experience}
        onSuccess={() => {
          editModal.close();
          loadExperiences();
        }}
      />
    </div>
  );
}

// =============================================================================
// EXPERIENCE CARD
// =============================================================================

interface ExperienceCardProps {
  experience: Experience;
  isProcessing: boolean;
  onProcess: () => void;
  onOptimize: () => void;
  onEdit: () => void;
  onDelete: () => void;
  onBulletsChange: () => void;
}

function ExperienceCard({
  experience,
  isProcessing,
  onProcess,
  onOptimize,
  onEdit,
  onDelete,
  onBulletsChange,
}: ExperienceCardProps) {
  const [expanded, setExpanded] = useState(false);
  const [newBullet, setNewBullet] = useState('');
  const [isAddingBullet, setIsAddingBullet] = useState(false);
  const { success, error: showError } = useToast();

  const formatDate = (date: string) => {
    return new Date(date).toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };

  async function handleAddBullet() {
    if (!newBullet.trim()) return;
    setIsAddingBullet(true);
    try {
      await experienceService.addBullet(experience.id, newBullet);
      setNewBullet('');
      onBulletsChange();
      success('Bullet added');
    } catch (err) {
      showError('Failed to add bullet');
    } finally {
      setIsAddingBullet(false);
    }
  }

  async function handleDeleteBullet(bulletId: string) {
    try {
      await experienceService.deleteBullet(experience.id, bulletId);
      onBulletsChange();
    } catch (err) {
      showError('Failed to delete bullet');
    }
  }

  return (
    <Card>
      <div className="flex items-start gap-4">
        {/* Company Icon */}
        <div className="w-12 h-12 bg-slate-100 rounded-lg flex items-center justify-center text-slate-600 font-semibold text-lg">
          {experience.company.charAt(0)}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between">
            <div>
              <h3 className="font-semibold text-slate-900">{experience.title}</h3>
              <p className="text-slate-600">{experience.company}</p>
              <p className="text-sm text-slate-500">
                {formatDate(experience.start_date)} –{' '}
                {experience.is_current ? 'Present' : experience.end_date ? formatDate(experience.end_date) : ''}
                {experience.location && ` · ${experience.location}`}
              </p>
            </div>

            <div className="flex items-center gap-2">
              {experience.is_processed ? (
                <Badge variant="success">Processed</Badge>
              ) : (
                <Badge>Not processed</Badge>
              )}
              <Button variant="ghost" size="sm" onClick={onEdit}>
                Edit
              </Button>
              <Button variant="ghost" size="sm" onClick={onDelete}>
                Delete
              </Button>
            </div>
          </div>

          {/* Processed Metadata */}
          {experience.processed_metadata && (
            <div className="mt-3 flex flex-wrap gap-2">
              {experience.processed_metadata.technical_stack?.slice(0, 5).map((tech) => (
                <Badge key={tech} variant="info">
                  {tech}
                </Badge>
              ))}
            </div>
          )}

          {/* Action Buttons */}
          <div className="mt-4 flex gap-2">
            {!experience.is_processed && (
              <Button
                size="sm"
                variant="outline"
                onClick={onProcess}
                isLoading={isProcessing}
              >
                Process with AI
              </Button>
            )}
            {experience.bullets?.length > 0 && (
              <Button
                size="sm"
                variant="outline"
                onClick={onOptimize}
                isLoading={isProcessing}
              >
                Optimize Bullets
              </Button>
            )}
            <Button
              size="sm"
              variant="ghost"
              onClick={() => setExpanded(!expanded)}
            >
              {expanded ? 'Hide' : 'Show'} Bullets ({experience.bullets?.length || 0})
            </Button>
          </div>

          {/* Bullets Section */}
          {expanded && (
            <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
              {experience.bullets?.map((bullet) => (
                <BulletItem
                  key={bullet.id}
                  bullet={bullet}
                  onDelete={() => handleDeleteBullet(bullet.id)}
                />
              ))}

              {/* Add Bullet Form */}
              <div className="flex gap-2">
                <input
                  type="text"
                  value={newBullet}
                  onChange={(e) => setNewBullet(e.target.value)}
                  placeholder="Add a bullet point..."
                  className="flex-1 px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  onKeyDown={(e) => e.key === 'Enter' && handleAddBullet()}
                />
                <Button
                  size="sm"
                  onClick={handleAddBullet}
                  isLoading={isAddingBullet}
                  disabled={!newBullet.trim()}
                >
                  Add
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}

// =============================================================================
// BULLET ITEM
// =============================================================================

interface BulletItemProps {
  bullet: ExperienceBullet;
  onDelete: () => void;
}

function BulletItem({ bullet, onDelete }: BulletItemProps) {
  return (
    <div className="flex items-start gap-3 group">
      <span className="text-slate-400 mt-1">•</span>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-slate-700">
          {bullet.optimized_text || bullet.original_text}
        </p>
        {bullet.optimized_text && bullet.optimized_text !== bullet.original_text && (
          <p className="text-xs text-slate-400 mt-1 line-through">
            {bullet.original_text}
          </p>
        )}
        <div className="flex items-center gap-2 mt-1">
          {bullet.category && (
            <Badge variant="default">{bullet.category}</Badge>
          )}
          {bullet.has_placeholder && (
            <Badge variant="warning">Has placeholder</Badge>
          )}
        </div>
      </div>
      <button
        onClick={onDelete}
        className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-red-500 transition-opacity"
      >
        ×
      </button>
    </div>
  );
}

// =============================================================================
// EXPERIENCE MODAL
// =============================================================================

interface ExperienceModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  experience?: Experience;
}

function ExperienceModal({ isOpen, onClose, onSuccess, experience }: ExperienceModalProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { success, error: showError } = useToast();
  
  const initialValues: ExperienceFormData = useMemo(() => ({
    company: experience?.company || '',
    title: experience?.title || '',
    location: experience?.location || '',
    start_date: experience?.start_date?.split('T')[0] || '',
    end_date: experience?.end_date?.split('T')[0] || '',
    is_current: experience?.is_current || false,
    raw_description: experience?.raw_description || '',
  }), [experience]);

  const { values, handleChange, setFieldValue, reset } = useForm(initialValues);

  useEffect(() => {
    if (isOpen) {
      reset(initialValues);
    }
  }, [isOpen, initialValues, reset]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    
    try {
      if (experience) {
        await experienceService.update(experience.id, values);
        success('Experience updated');
      } else {
        await experienceService.create(values);
        success('Experience added');
      }
      onSuccess();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Failed to save experience');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={experience ? 'Edit Experience' : 'Add Experience'}
      size="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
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

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Start Date"
            type="date"
            value={values.start_date}
            onChange={handleChange('start_date')}
            required
          />
          <Input
            label="End Date"
            type="date"
            value={values.end_date}
            onChange={handleChange('end_date')}
            disabled={values.is_current}
          />
        </div>

        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={values.is_current}
            onChange={(e) => setFieldValue('is_current', e.target.checked)}
            className="rounded border-slate-300"
          />
          <span className="text-sm text-slate-700">I currently work here</span>
        </label>

        <Textarea
          label="Description"
          value={values.raw_description}
          onChange={handleChange('raw_description')}
          rows={5}
          placeholder="Describe your responsibilities and achievements. AI will help extract and optimize bullet points."
          helperText="You can paste your entire job description here. AI will extract key points."
        />

        <div className="flex justify-end gap-3 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" isLoading={isSubmitting}>
            {experience ? 'Save Changes' : 'Add Experience'}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

// Icons
function BriefcaseIcon({ className = 'w-5 h-5' }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  );
}

export default ExperiencesPage;
