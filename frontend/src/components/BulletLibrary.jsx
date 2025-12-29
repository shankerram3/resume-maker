import { useState, useEffect } from 'react';
import { bulletApi } from '../services/api';
import { Plus, Edit2, Trash2, Search } from 'lucide-react';
import toast from 'react-hot-toast';

export default function BulletLibrary() {
  const [bullets, setBullets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategories, setSelectedCategories] = useState([]);
  const [categories, setCategories] = useState([]);

  const [formData, setFormData] = useState({
    content: '',
    categories: [],
    tags: [],
    metrics: '',
    impact_score: 5,
  });

  useEffect(() => {
    loadBullets();
    loadCategories();
  }, [selectedCategories, searchTerm]);

  const loadBullets = async () => {
    try {
      const params = {
        limit: 100,
        ...(selectedCategories.length > 0 && { categories: selectedCategories }),
        ...(searchTerm && { search: searchTerm }),
      };
      const response = await bulletApi.list(params);
      setBullets(response.data);
    } catch (error) {
      toast.error('Failed to load bullets');
    } finally {
      setLoading(false);
    }
  };

  const loadCategories = async () => {
    try {
      const response = await bulletApi.getCategories();
      setCategories(response.data);
    } catch (error) {
      console.error('Failed to load categories');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.content) {
      toast.error('Content is required');
      return;
    }

    try {
      await bulletApi.create(formData);
      toast.success('Bullet added successfully!');
      setShowAddForm(false);
      setFormData({
        content: '',
        categories: [],
        tags: [],
        metrics: '',
        impact_score: 5,
      });
      loadBullets();
    } catch (error) {
      toast.error('Failed to add bullet');
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this bullet?')) return;

    try {
      await bulletApi.delete(id);
      toast.success('Bullet deleted');
      loadBullets();
    } catch (error) {
      toast.error('Failed to delete bullet');
    }
  };

  const toggleCategory = (category) => {
    setSelectedCategories((prev) =>
      prev.includes(category)
        ? prev.filter((c) => c !== category)
        : [...prev, category]
    );
  };

  return (
    <div className="max-w-7xl mx-auto p-6">
      <div className="mb-8">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Bullet Library</h1>
            <p className="text-gray-600">
              Manage your reusable experience bullets
            </p>
          </div>
          <button
            onClick={() => setShowAddForm(!showAddForm)}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 flex items-center gap-2"
          >
            <Plus size={20} />
            Add Bullet
          </button>
        </div>

        {/* Search and Filters */}
        <div className="flex gap-4 mb-4">
          <div className="flex-1 relative">
            <Search
              className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400"
              size={20}
            />
            <input
              type="text"
              placeholder="Search bullets..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </div>

        {/* Category Filters */}
        {categories.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-6">
            {categories.map((category) => (
              <button
                key={category}
                onClick={() => toggleCategory(category)}
                className={`px-3 py-1 rounded-full text-sm transition-colors ${
                  selectedCategories.includes(category)
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                {category}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Add Form */}
      {showAddForm && (
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <h3 className="text-lg font-semibold mb-4">Add New Bullet</h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Content *
              </label>
              <textarea
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500"
                rows="3"
                placeholder="Describe your achievement using STAR format..."
                value={formData.content}
                onChange={(e) =>
                  setFormData({ ...formData, content: e.target.value })
                }
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Categories (comma-separated)
                </label>
                <input
                  type="text"
                  placeholder="backend, python, api"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  value={formData.categories.join(', ')}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      categories: e.target.value
                        .split(',')
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Tags (comma-separated)
                </label>
                <input
                  type="text"
                  placeholder="scalability, performance"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  value={formData.tags.join(', ')}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      tags: e.target.value
                        .split(',')
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Metrics
                </label>
                <input
                  type="text"
                  placeholder="40% improvement, 10K+ users"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  value={formData.metrics}
                  onChange={(e) =>
                    setFormData({ ...formData, metrics: e.target.value })
                  }
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Impact Score (0-10)
                </label>
                <input
                  type="number"
                  min="0"
                  max="10"
                  step="0.5"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  value={formData.impact_score}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      impact_score: parseFloat(e.target.value),
                    })
                  }
                />
              </div>
            </div>

            <div className="flex gap-2">
              <button
                type="submit"
                className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
              >
                Add Bullet
              </button>
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Bullets List */}
      <div className="space-y-4">
        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
          </div>
        ) : bullets.length === 0 ? (
          <div className="text-center py-12 bg-gray-50 rounded-lg">
            <p className="text-gray-500">No bullets found. Add your first one!</p>
          </div>
        ) : (
          bullets.map((bullet) => (
            <div
              key={bullet.id}
              className="bg-white rounded-lg shadow p-4 hover:shadow-md transition-shadow"
            >
              <div className="flex justify-between items-start">
                <div className="flex-1">
                  <p className="text-gray-800 mb-2">{bullet.content}</p>
                  
                  <div className="flex flex-wrap gap-2 mb-2">
                    {bullet.categories.map((cat) => (
                      <span
                        key={cat}
                        className="px-2 py-1 bg-primary-100 text-primary-700 rounded text-xs"
                      >
                        {cat}
                      </span>
                    ))}
                    {bullet.tags.map((tag) => (
                      <span
                        key={tag}
                        className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>

                  <div className="flex gap-4 text-sm text-gray-500">
                    {bullet.metrics && (
                      <span>📊 {bullet.metrics}</span>
                    )}
                    <span>⭐ Impact: {bullet.impact_score}/10</span>
                    <span>🔄 Used: {bullet.times_used} times</span>
                  </div>
                </div>

                <div className="flex gap-2">
                  <button
                    className="p-2 text-red-600 hover:bg-red-50 rounded"
                    onClick={() => handleDelete(bullet.id)}
                  >
                    <Trash2 size={18} />
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
