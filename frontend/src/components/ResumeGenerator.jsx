import { useState } from 'react';
import { resumeApi, bulletApi } from '../services/api';
import { FileText, Loader2, Download } from 'lucide-react';
import toast from 'react-hot-toast';

export default function ResumeGenerator() {
  const [formData, setFormData] = useState({
    jobDescription: '',
    personalInfo: {
      name: '',
      email: '',
      phone: '',
      location: '',
      linkedin: '',
      github: '',
      website: '',
    },
    summary: '',
    template: 'modern',
    maxBulletsPerJob: 4,
    autoSelectBullets: true,
    experiences: [
      {
        job_title: '',
        company: '',
        date_range: '',
        bullet_ids: [],
        section: 'experience',
      },
    ],
  });

  const [loading, setLoading] = useState(false);
  const [generatedResume, setGeneratedResume] = useState(null);
  const [availableBullets, setAvailableBullets] = useState([]);

  const handleInputChange = (field, value, index = null) => {
    if (field.startsWith('personalInfo.')) {
      const infoField = field.split('.')[1];
      setFormData({
        ...formData,
        personalInfo: {
          ...formData.personalInfo,
          [infoField]: value,
        },
      });
    } else if (index !== null) {
      const newExperiences = [...formData.experiences];
      newExperiences[index][field] = value;
      setFormData({ ...formData, experiences: newExperiences });
    } else {
      setFormData({ ...formData, [field]: value });
    }
  };

  const addExperience = () => {
    setFormData({
      ...formData,
      experiences: [
        ...formData.experiences,
        {
          job_title: '',
          company: '',
          date_range: '',
          bullet_ids: [],
          section: 'experience',
        },
      ],
    });
  };

  const removeExperience = (index) => {
    const newExperiences = formData.experiences.filter((_, i) => i !== index);
    setFormData({ ...formData, experiences: newExperiences });
  };

  const loadBullets = async () => {
    try {
      const response = await bulletApi.list({ limit: 100 });
      setAvailableBullets(response.data);
    } catch (error) {
      toast.error('Failed to load bullets');
    }
  };

  const handleGenerate = async () => {
    if (!formData.jobDescription) {
      toast.error('Please enter a job description');
      return;
    }

    if (!formData.personalInfo.name || !formData.personalInfo.email) {
      toast.error('Please fill in your name and email');
      return;
    }

    setLoading(true);
    try {
      const response = await resumeApi.generate(formData);
      setGeneratedResume(response.data);
      toast.success('Resume generated successfully!');
    } catch (error) {
      console.error('Error generating resume:', error);
      toast.error(error.response?.data?.detail || 'Failed to generate resume');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Generate Your Resume
        </h1>
        <p className="text-gray-600">
          Paste a job description and let AI optimize your resume
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Left Column - Input Form */}
        <div className="space-y-6">
          {/* Job Description */}
          <div className="bg-white rounded-lg shadow p-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Job Description *
            </label>
            <textarea
              className="w-full h-64 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              placeholder="Paste the full job description here..."
              value={formData.jobDescription}
              onChange={(e) => handleInputChange('jobDescription', e.target.value)}
            />
          </div>

          {/* Personal Info */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Personal Information</h3>
            <div className="grid grid-cols-2 gap-4">
              <input
                type="text"
                placeholder="Full Name *"
                className="col-span-2 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.name}
                onChange={(e) => handleInputChange('personalInfo.name', e.target.value)}
              />
              <input
                type="email"
                placeholder="Email *"
                className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.email}
                onChange={(e) => handleInputChange('personalInfo.email', e.target.value)}
              />
              <input
                type="tel"
                placeholder="Phone"
                className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.phone}
                onChange={(e) => handleInputChange('personalInfo.phone', e.target.value)}
              />
              <input
                type="text"
                placeholder="Location"
                className="col-span-2 px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.location}
                onChange={(e) => handleInputChange('personalInfo.location', e.target.value)}
              />
              <input
                type="url"
                placeholder="LinkedIn URL"
                className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.linkedin}
                onChange={(e) => handleInputChange('personalInfo.linkedin', e.target.value)}
              />
              <input
                type="url"
                placeholder="GitHub URL"
                className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                value={formData.personalInfo.github}
                onChange={(e) => handleInputChange('personalInfo.github', e.target.value)}
              />
            </div>
          </div>

          {/* Experiences */}
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-semibold">Experience Entries</h3>
              <button
                onClick={addExperience}
                className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600"
              >
                + Add Experience
              </button>
            </div>

            {formData.experiences.map((exp, index) => (
              <div key={index} className="mb-4 p-4 border border-gray-200 rounded-lg">
                <div className="flex justify-between items-start mb-3">
                  <span className="text-sm font-medium text-gray-700">
                    Experience {index + 1}
                  </span>
                  {formData.experiences.length > 1 && (
                    <button
                      onClick={() => removeExperience(index)}
                      className="text-red-500 hover:text-red-700 text-sm"
                    >
                      Remove
                    </button>
                  )}
                </div>

                <div className="space-y-3">
                  <input
                    type="text"
                    placeholder="Job Title"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                    value={exp.job_title}
                    onChange={(e) =>
                      handleInputChange('job_title', e.target.value, index)
                    }
                  />
                  <input
                    type="text"
                    placeholder="Company"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                    value={exp.company}
                    onChange={(e) =>
                      handleInputChange('company', e.target.value, index)
                    }
                  />
                  <input
                    type="text"
                    placeholder="Date Range (e.g., Jan 2020 - Present)"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                    value={exp.date_range}
                    onChange={(e) =>
                      handleInputChange('date_range', e.target.value, index)
                    }
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Settings */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold mb-4">Settings</h3>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Bullets per Job
                </label>
                <input
                  type="number"
                  min="1"
                  max="10"
                  className="w-32 px-3 py-2 border border-gray-300 rounded-lg"
                  value={formData.maxBulletsPerJob}
                  onChange={(e) =>
                    handleInputChange('maxBulletsPerJob', parseInt(e.target.value))
                  }
                />
              </div>

              <div className="flex items-center">
                <input
                  type="checkbox"
                  id="auto-select"
                  className="w-4 h-4 text-primary-500 rounded"
                  checked={formData.autoSelectBullets}
                  onChange={(e) =>
                    handleInputChange('autoSelectBullets', e.target.checked)
                  }
                />
                <label htmlFor="auto-select" className="ml-2 text-sm text-gray-700">
                  Auto-select best matching bullets using AI
                </label>
              </div>
            </div>
          </div>

          {/* Generate Button */}
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="w-full py-3 bg-primary-600 text-white font-semibold rounded-lg hover:bg-primary-700 disabled:bg-gray-400 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="animate-spin" size={20} />
                Generating...
              </>
            ) : (
              <>
                <FileText size={20} />
                Generate Resume
              </>
            )}
          </button>
        </div>

        {/* Right Column - Preview/Result */}
        <div className="lg:sticky lg:top-6 h-fit">
          {generatedResume ? (
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold mb-4">Resume Generated!</h3>
              
              {/* Stats */}
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="p-4 bg-green-50 rounded-lg">
                  <div className="text-2xl font-bold text-green-600">
                    {Math.round(generatedResume.ats_score || 0)}%
                  </div>
                  <div className="text-sm text-gray-600">ATS Score</div>
                </div>
                <div className="p-4 bg-blue-50 rounded-lg">
                  <div className="text-2xl font-bold text-blue-600">
                    {generatedResume.total_bullets}
                  </div>
                  <div className="text-sm text-gray-600">Total Bullets</div>
                </div>
              </div>

              {/* Keyword Matches */}
              {generatedResume.keyword_density && (
                <div className="mb-6">
                  <h4 className="font-medium mb-2">Matched Keywords</h4>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(generatedResume.keyword_density)
                      .slice(0, 10)
                      .map(([keyword, count]) => (
                        <span
                          key={keyword}
                          className="px-2 py-1 bg-primary-100 text-primary-700 rounded text-sm"
                        >
                          {keyword} ({count})
                        </span>
                      ))}
                  </div>
                </div>
              )}

              {/* Download Button */}
              <a
                href={resumeApi.download(generatedResume.id)}
                download
                className="w-full py-3 bg-green-600 text-white font-semibold rounded-lg hover:bg-green-700 flex items-center justify-center gap-2"
              >
                <Download size={20} />
                Download PDF
              </a>
            </div>
          ) : (
            <div className="bg-gray-50 rounded-lg p-12 text-center">
              <FileText size={48} className="mx-auto text-gray-400 mb-4" />
              <p className="text-gray-600">
                Your resume preview will appear here
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
