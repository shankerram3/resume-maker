import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Bullet Points API
export const bulletApi = {
  create: (data) => api.post('/bullets/', data),
  createBulk: (data) => api.post('/bullets/bulk', data),
  list: (params) => api.get('/bullets/', { params }),
  get: (id) => api.get(`/bullets/${id}`),
  update: (id, data) => api.patch(`/bullets/${id}`, data),
  delete: (id) => api.delete(`/bullets/${id}`),
  getCategories: () => api.get('/bullets/categories/list'),
  getTags: () => api.get('/bullets/tags/list'),
};

// Resume API
export const resumeApi = {
  generate: (data) => api.post('/resumes/generate', data),
  list: (params) => api.get('/resumes/', { params }),
  get: (id) => api.get(`/resumes/${id}`),
  update: (id, data) => api.patch(`/resumes/${id}`, data),
  delete: (id) => api.delete(`/resumes/${id}`),
  download: (id) => {
    return `${API_BASE_URL}/api/v1/resumes/${id}/download`;
  },
};

export default api;
