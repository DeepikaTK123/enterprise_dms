import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';

const API_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // FormData must set its own multipart boundary — remove default JSON header.
  if (config.data instanceof FormData) {
    if (typeof config.headers.delete === 'function') {
      config.headers.delete('Content-Type');
    } else {
      delete config.headers['Content-Type'];
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      const refresh = localStorage.getItem('refresh_token');
      if (refresh && !error.config?.url?.includes('/auth/refresh')) {
        try {
          const { data } = await axios.post(`${API_URL}/auth/refresh`, {
            refresh_token: refresh,
          });
          localStorage.setItem('access_token', data.access_token);
          localStorage.setItem('refresh_token', data.refresh_token);
          if (error.config) {
            error.config.headers.Authorization = `Bearer ${data.access_token}`;
            return api.request(error.config);
          }
        } catch {
          localStorage.clear();
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  },
);

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified?: boolean;
  role: { id: string; name: string; description?: string };
  created_at?: string;
}

export interface Role {
  id: string;
  name: string;
  description?: string;
}

export interface DocumentVersion {
  id: string;
  document_id: string;
  version_number: number;
  file_name: string;
  original_file_name: string;
  mime_type: string;
  file_size_bytes: number;
  change_notes?: string;
  created_at: string;
}

export interface Document {
  id: string;
  title: string;
  description?: string;
  status: string;
  folder_id?: string;
  owner_id: string;
  current_version?: DocumentVersion;
  created_at: string;
  updated_at: string;
}

export interface Folder {
  id: string;
  name: string;
  description?: string;
  parent_id?: string;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

export interface FolderContents {
  folder: Folder;
  subfolders: Folder[];
  document_count: number;
}

export interface Share {
  id: string;
  document_id: string;
  shared_by: string;
  shared_with_user_id: string;
  permission: string;
  expires_at?: string;
  created_at: string;
  document?: Document;
}

export interface Favorite {
  id: string;
  user_id: string;
  document_id: string;
  created_at: string;
  document?: Document;
}

export interface AIResult {
  document_id: string;
  status: string;
  summary?: string;
  classification?: string;
  ocr_text?: string;
  entities?: Record<string, unknown>;
  tags: { id: string; name: string }[];
}

export interface DuplicateDoc {
  id: string;
  title: string;
  owner_id: string;
}

export interface ChatMessage {
  id?: string;
  role: string;
  content: string;
}

export interface AuditLog {
  id: string;
  user_id?: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  ip_address?: string;
  created_at: string;
}

export interface AuditLog {
  id: string;
  user_id?: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  ip_address?: string;
  created_at: string;
}

export interface DashboardCategoryItem {
  name: string;
  count: number;
}

export interface DashboardContributor {
  name: string;
  bytes: number;
}

export interface DashboardStorageMonth {
  month: string;
  bytes: number;
}

export interface DashboardActivityItem {
  id: string;
  action: string;
  text: string;
  created_at: string;
}

export interface DashboardAIInsights {
  duplicates: number;
  unclassified: number;
  large_documents: number;
  pending_ai: number;
}

export interface DashboardRecentDocument {
  document: Document;
  owner_name: string;
  classification?: string;
}

export interface DashboardStats {
  total_documents: number;
  total_folders: number;
  total_tags: number;
  storage_bytes: number;
  documents_added_this_month: number;
  folders_added_this_month: number;
  categories: DashboardCategoryItem[];
  ai_insights: DashboardAIInsights;
  storage_by_month: DashboardStorageMonth[];
  top_contributors: DashboardContributor[];
  recent_documents: DashboardRecentDocument[];
  recent_activity: DashboardActivityItem[];
}

export interface Notification {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
  created_at: string;
}

export interface SearchResultItem {
  document: Document;
  score?: number;
  match_type: string;
}

export function getApiErrorMessage(err: unknown, fallback: string): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) =>
        typeof item === 'object' && item && 'msg' in item ? String((item as { msg: string }).msg) : String(item),
      )
      .join(', ');
  }
  return fallback;
}

export function formatFileSize(bytes?: number) {
  if (!bytes) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
