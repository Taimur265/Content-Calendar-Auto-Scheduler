import axios from 'axios';
import type {
  User, Content, ScheduledPost, Trend, ContentIdea,
  PlatformConnection, Notification, AuthTokens, PaginatedResponse,
  Platform, OptimalTime, ContentStatus
} from '../types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor for token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Token expired, try to refresh
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const response = await api.post('/auth/refresh');
          const { access_token, refresh_token } = response.data;
          localStorage.setItem('access_token', access_token);
          localStorage.setItem('refresh_token', refresh_token);

          // Retry original request
          error.config.headers.Authorization = `Bearer ${access_token}`;
          return api(error.config);
        } catch {
          // Refresh failed, logout
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: async (username: string, password: string): Promise<AuthTokens> => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    const response = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  register: async (data: { email: string; username: string; password: string; full_name?: string }): Promise<User> => {
    const response = await api.post('/auth/register', data);
    return response.data;
  },

  getCurrentUser: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },
};

// Content API
export const contentApi = {
  list: async (page = 1, size = 20, status?: ContentStatus): Promise<PaginatedResponse<Content>> => {
    const params = new URLSearchParams({ page: String(page), size: String(size) });
    if (status) params.append('status', status);
    const response = await api.get(`/content?${params}`);
    return response.data;
  },

  get: async (id: number): Promise<Content> => {
    const response = await api.get(`/content/${id}`);
    return response.data;
  },

  create: async (data: Partial<Content>): Promise<Content> => {
    const response = await api.post('/content', data);
    return response.data;
  },

  update: async (id: number, data: Partial<Content>): Promise<Content> => {
    const response = await api.put(`/content/${id}`, data);
    return response.data;
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/content/${id}`);
  },

  submitForApproval: async (id: number): Promise<void> => {
    await api.post(`/content/${id}/submit-for-approval`);
  },

  approve: async (id: number, status: string, comments?: string): Promise<void> => {
    await api.post(`/content/${id}/approve`, { status, comments });
  },
};

// Calendar API
export const calendarApi = {
  getScheduledPosts: async (startDate?: string, endDate?: string, platform?: Platform): Promise<ScheduledPost[]> => {
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    if (platform) params.append('platform', platform);
    const response = await api.get(`/calendar/scheduled?${params}`);
    return response.data;
  },

  schedulePost: async (data: { content_id: number; platform: Platform; scheduled_time: string; reminder_time?: string }): Promise<ScheduledPost> => {
    const response = await api.post('/calendar/schedule', data);
    return response.data;
  },

  updateScheduledPost: async (id: number, data: { scheduled_time?: string; reminder_time?: string }): Promise<ScheduledPost> => {
    const response = await api.put(`/calendar/scheduled/${id}`, data);
    return response.data;
  },

  deleteScheduledPost: async (id: number): Promise<void> => {
    await api.delete(`/calendar/scheduled/${id}`);
  },

  getOptimalTimes: async (platform: Platform): Promise<OptimalTime[]> => {
    const response = await api.get(`/calendar/optimal-times?platform=${platform}`);
    return response.data;
  },
};

// Trends API
export const trendsApi = {
  list: async (page = 1, size = 20, filters?: { platform?: string; trend_type?: string; category?: string }): Promise<PaginatedResponse<Trend>> => {
    const params = new URLSearchParams({ page: String(page), size: String(size) });
    if (filters?.platform) params.append('platform', filters.platform);
    if (filters?.trend_type) params.append('trend_type', filters.trend_type);
    if (filters?.category) params.append('category', filters.category);
    const response = await api.get(`/trends?${params}`);
    return response.data;
  },

  getTop: async (platform?: string, limit = 10): Promise<Trend[]> => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (platform) params.append('platform', platform);
    const response = await api.get(`/trends/top?${params}`);
    return response.data;
  },

  getTrendingSounds: async (limit = 20): Promise<Trend[]> => {
    const response = await api.get(`/trends/sounds?limit=${limit}`);
    return response.data;
  },

  getTrendingTopics: async (platform = 'youtube', category?: string, region = 'US'): Promise<Trend[]> => {
    const params = new URLSearchParams({ platform, region });
    if (category) params.append('category', category);
    const response = await api.get(`/trends/topics?${params}`);
    return response.data;
  },

  generateIdea: async (data: { niche: string; trend_id?: number; style?: string; target_audience?: string }): Promise<ContentIdea> => {
    const response = await api.post('/trends/generate-idea', data);
    return response.data;
  },

  getSavedIdeas: async (): Promise<ContentIdea[]> => {
    const response = await api.get('/trends/ideas/saved');
    return response.data;
  },

  saveIdea: async (id: number): Promise<void> => {
    await api.post(`/trends/ideas/${id}/save`);
  },

  getRisingTrends: async (platform?: string, limit = 10): Promise<Trend[]> => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (platform) params.append('platform', platform);
    const response = await api.get(`/trends/predictions/rising?${params}`);
    return response.data;
  },
};

// Platform API
export const platformApi = {
  getConnections: async (): Promise<PlatformConnection[]> => {
    const response = await api.get('/platforms/connections');
    return response.data;
  },

  getOAuthUrl: async (platform: Platform): Promise<{ auth_url: string }> => {
    const response = await api.get(`/platforms/oauth/${platform}/url`);
    return response.data;
  },

  handleCallback: async (platform: Platform, code: string): Promise<void> => {
    await api.post(`/platforms/oauth/${platform}/callback?code=${code}`);
  },

  disconnect: async (platform: Platform): Promise<void> => {
    await api.delete(`/platforms/connections/${platform}`);
  },
};

// Notifications API
export const notificationsApi = {
  list: async (unreadOnly = false, limit = 50): Promise<Notification[]> => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (unreadOnly) params.append('unread_only', 'true');
    const response = await api.get(`/notifications?${params}`);
    return response.data;
  },

  getUnreadCount: async (): Promise<{ unread_count: number }> => {
    const response = await api.get('/notifications/unread-count');
    return response.data;
  },

  markAsRead: async (id: number): Promise<void> => {
    await api.post(`/notifications/${id}/read`);
  },

  markAllAsRead: async (): Promise<void> => {
    await api.post('/notifications/read-all');
  },

  delete: async (id: number): Promise<void> => {
    await api.delete(`/notifications/${id}`);
  },
};

export default api;
