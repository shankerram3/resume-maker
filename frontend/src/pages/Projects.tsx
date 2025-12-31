/**
 * Projects Page
 * Manage personal projects with bullet points
 */
import { useState, useEffect } from 'react';
import type { Project, ProjectBullet } from '../types';
import { projectService } from '../services/api';
import { useToast } from '../context/ToastContext';
import {
  Button,
  Card,
  Input,
  Textarea,
  Modal,
  Badge,
  EmptyState,
  Skeleton,
} from '../components/ui';

// Icons
const FolderIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
  </svg>
);

const PlusIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
  </svg>
);

const EditIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
  </svg>
);

const TrashIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
  </svg>
);

const ChevronDownIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
  </svg>
);

const LinkIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
  </svg>
);

const CodeIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
  </svg>
);

const SparklesIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z" />
  </svg>
);

interface ProjectFormData {
  name: string;
  description: string;
  tech_stack: string;
  url: string;
  github_url: string;
  start_date: string;
  end_date: string;
}

const emptyFormData: ProjectFormData = {
  name: '',
  description: '',
  tech_stack: '',
  url: '',
  github_url: '',
  start_date: '',
  end_date: '',
};

export default function Projects() {
  const toast = useToast();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [formData, setFormData] = useState<ProjectFormData>(emptyFormData);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [processingId, setProcessingId] = useState<string | null>(null);

  // Bullet management
  const [newBullet, setNewBullet] = useState('');
  const [addingBulletTo, setAddingBulletTo] = useState<string | null>(null);

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      const data = await projectService.getAll();
      setProjects(data);
    } catch (error) {
      toast.error('Failed to load projects');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenModal = (project?: Project) => {
    if (project) {
      setEditingProject(project);
      setFormData({
        name: project.name,
        description: project.description || '',
        tech_stack: project.tech_stack?.join(', ') || '',
        url: project.url || '',
        github_url: project.github_url || '',
        start_date: project.start_date || '',
        end_date: project.end_date || '',
      });
    } else {
      setEditingProject(null);
      setFormData(emptyFormData);
    }
    setShowModal(true);
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setEditingProject(null);
    setFormData(emptyFormData);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!formData.name.trim()) {
      toast.warning('Project name is required');
      return;
    }

    setSaving(true);
    try {
      const projectData = {
        name: formData.name,
        description: formData.description || undefined,
        tech_stack: formData.tech_stack
          ? formData.tech_stack.split(',').map((s) => s.trim()).filter(Boolean)
          : [],
        url: formData.url || undefined,
        github_url: formData.github_url || undefined,
        start_date: formData.start_date || undefined,
        end_date: formData.end_date || undefined,
      };

      if (editingProject) {
        await projectService.update(editingProject.id, projectData);
        toast.success('Project updated successfully');
      } else {
        await projectService.create(projectData);
        toast.success('Project created successfully');
      }
      
      handleCloseModal();
      fetchProjects();
    } catch (error) {
      toast.error(editingProject ? 'Failed to update project' : 'Failed to create project');
      console.error(error);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this project?')) return;
    
    setDeletingId(id);
    try {
      await projectService.delete(id);
      toast.success('Project deleted');
      setProjects(projects.filter((p) => p.id !== id));
    } catch (error) {
      toast.error('Failed to delete project');
      console.error(error);
    } finally {
      setDeletingId(null);
    }
  };

  const handleProcess = async (id: string) => {
    setProcessingId(id);
    try {
      await projectService.process(id);
      toast.success('Project processed with AI');
      fetchProjects();
    } catch (error) {
      toast.error('Failed to process project');
      console.error(error);
    } finally {
      setProcessingId(null);
    }
  };

  const toggleExpand = (id: string) => {
    setExpandedId(expandedId === id ? null : id);
  };

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto space-y-4">
        <div className="flex justify-between items-center mb-6">
          <Skeleton className="h-8 w-32" />
          <Skeleton className="h-10 w-36" />
        </div>
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-32 w-full" />
        ))}
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Projects</h1>
          <p className="text-gray-500 mt-1">Showcase your personal and professional projects</p>
        </div>
        <Button onClick={() => handleOpenModal()}>
          <PlusIcon />
          <span>Add Project</span>
        </Button>
      </div>

      {/* Projects List */}
      {projects.length === 0 ? (
        <EmptyState
          icon={<FolderIcon />}
          title="No projects yet"
          description="Add your first project to showcase your work"
          action={
            <Button onClick={() => handleOpenModal()}>
              <PlusIcon />
              <span>Add Project</span>
            </Button>
          }
        />
      ) : (
        <div className="space-y-4">
          {projects.map((project) => (
            <Card key={project.id} className="overflow-hidden">
              {/* Project Header */}
              <div className="p-4 sm:p-6">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-2">
                      <div className="w-10 h-10 bg-indigo-100 rounded-lg flex items-center justify-center flex-shrink-0">
                        <FolderIcon />
                      </div>
                      <div className="min-w-0">
                        <h3 className="font-semibold text-gray-900 truncate">{project.name}</h3>
                        {(project.start_date || project.end_date) && (
                          <p className="text-sm text-gray-500">
                            {formatDate(project.start_date)}
                            {project.start_date && project.end_date && ' - '}
                            {formatDate(project.end_date)}
                            {project.start_date && !project.end_date && ' - Present'}
                          </p>
                        )}
                      </div>
                    </div>

                    {project.description && (
                      <p className="text-gray-600 text-sm mb-3">{project.description}</p>
                    )}

                    {/* Tech Stack */}
                    {project.tech_stack && project.tech_stack.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mb-3">
                        {project.tech_stack.map((tech, idx) => (
                          <Badge key={idx} variant="default">
                            {tech}
                          </Badge>
                        ))}
                      </div>
                    )}

                    {/* Links */}
                    <div className="flex flex-wrap gap-3">
                      {project.url && (
                        <a
                          href={project.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 text-sm text-blue-600 hover:text-blue-700"
                        >
                          <LinkIcon />
                          <span>Live Demo</span>
                        </a>
                      )}
                      {project.github_url && (
                        <a
                          href={project.github_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 text-sm text-gray-600 hover:text-gray-700"
                        >
                          <CodeIcon />
                          <span>Source Code</span>
                        </a>
                      )}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button
                      onClick={() => handleOpenModal(project)}
                      className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                      title="Edit"
                    >
                      <EditIcon />
                    </button>
                    <button
                      onClick={() => handleDelete(project.id)}
                      disabled={deletingId === project.id}
                      className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
                      title="Delete"
                    >
                      <TrashIcon />
                    </button>
                  </div>
                </div>

                {/* Expand/Collapse for bullets */}
                <button
                  onClick={() => toggleExpand(project.id)}
                  className="mt-4 flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700"
                >
                  <span
                    className={`transform transition-transform ${
                      expandedId === project.id ? 'rotate-180' : ''
                    }`}
                  >
                    <ChevronDownIcon />
                  </span>
                  <span>
                    {project.bullets?.length || 0} bullet point{project.bullets?.length !== 1 ? 's' : ''}
                  </span>
                </button>
              </div>

              {/* Expanded Bullets Section */}
              {expandedId === project.id && (
                <div className="border-t border-gray-100 bg-gray-50 p-4 sm:p-6">
                  {/* Process Button */}
                  <div className="mb-4">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleProcess(project.id)}
                      disabled={processingId === project.id}
                    >
                      <SparklesIcon />
                      <span>{processingId === project.id ? 'Processing...' : 'Process with AI'}</span>
                    </Button>
                  </div>

                  {/* Bullets List */}
                  {project.bullets && project.bullets.length > 0 ? (
                    <ul className="space-y-3">
                      {project.bullets.map((bullet: ProjectBullet) => (
                        <li
                          key={bullet.id}
                          className="bg-white rounded-lg p-3 border border-gray-200"
                        >
                          <div className="flex items-start gap-2">
                            <span className="text-gray-400 mt-1">•</span>
                            <div className="flex-1">
                              <p className="text-gray-700">{bullet.original_text}</p>
                              {bullet.optimized_text && bullet.optimized_text !== bullet.original_text && (
                                <p className="text-sm text-green-600 mt-1">
                                  ✨ {bullet.optimized_text}
                                </p>
                              )}
                              {bullet.keywords && bullet.keywords.length > 0 && (
                                <div className="flex flex-wrap gap-1 mt-2">
                                  {bullet.keywords.map((kw, idx) => (
                                    <span
                                      key={idx}
                                      className="text-xs px-2 py-0.5 bg-blue-50 text-blue-600 rounded"
                                    >
                                      {kw}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-gray-500 text-sm italic">
                      No bullet points yet. Click "Process with AI" to generate bullets from your project description.
                    </p>
                  )}

                  {/* Add Bullet Input */}
                  {addingBulletTo === project.id ? (
                    <div className="mt-4 flex gap-2">
                      <Input
                        value={newBullet}
                        onChange={(e) => setNewBullet(e.target.value)}
                        placeholder="Add a new bullet point..."
                        className="flex-1"
                      />
                      <Button
                        size="sm"
                        onClick={() => {
                          setAddingBulletTo(null);
                          setNewBullet('');
                        }}
                        variant="ghost"
                      >
                        Cancel
                      </Button>
                    </div>
                  ) : (
                    <button
                      onClick={() => setAddingBulletTo(project.id)}
                      className="mt-4 text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1"
                    >
                      <PlusIcon />
                      <span>Add bullet point</span>
                    </button>
                  )}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      {/* Add/Edit Modal */}
      <Modal
        isOpen={showModal}
        onClose={handleCloseModal}
        title={editingProject ? 'Edit Project' : 'Add Project'}
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Project Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="My Awesome Project"
            required
          />

          <Textarea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder="A brief description of your project..."
            rows={3}
          />

          <Input
            label="Technologies"
            value={formData.tech_stack}
            onChange={(e) => setFormData({ ...formData, tech_stack: e.target.value })}
            placeholder="React, TypeScript, Node.js (comma-separated)"
            helperText="Separate technologies with commas"
          />

          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Start Date"
              type="date"
              value={formData.start_date}
              onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
            />
            <Input
              label="End Date"
              type="date"
              value={formData.end_date}
              onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
              helperText="Leave empty if ongoing"
            />
          </div>

          <Input
            label="Live URL"
            type="url"
            value={formData.url}
            onChange={(e) => setFormData({ ...formData, url: e.target.value })}
            placeholder="https://myproject.com"
          />

          <Input
            label="GitHub URL"
            type="url"
            value={formData.github_url}
            onChange={(e) => setFormData({ ...formData, github_url: e.target.value })}
            placeholder="https://github.com/username/repo"
          />

          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="ghost" onClick={handleCloseModal}>
              Cancel
            </Button>
            <Button type="submit" isLoading={saving}>
              {editingProject ? 'Update' : 'Create'} Project
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
