import axios from 'axios';

const defaultApiUrl =
  typeof window !== 'undefined' &&
  window.location.hostname === 'localhost'
    ? 'http://localhost:8080'
    : '/api';

export const API_BASE_URL = (
  import.meta.env.VITE_API_URL || defaultApiUrl
).replace(/\/+$/, '');

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
  },
});

let activeWorkspaceId = null;

export function setActiveWorkspaceId(workspaceId) {
  activeWorkspaceId = workspaceId;
}

api.interceptors.request.use((config) => {
  if (activeWorkspaceId) {
    config.headers['X-Workspace-ID'] = activeWorkspaceId;
  }

  return config;
});