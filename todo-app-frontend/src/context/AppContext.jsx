import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';

import { api, setActiveWorkspaceId } from '../api/client';


const AppContext = createContext(null);


function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  return 'Не удалось выполнить запрос';
}


export function AppProvider({ children }) {
  const [user, setUser] = useState(null);

  const [workspaces, setWorkspaces] = useState([]);
  const [currentWorkspaceId, setCurrentWorkspaceId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);


  const currentWorkspace = useMemo(
    () => workspaces.find(
      (workspace) => workspace.id === currentWorkspaceId
    ) ?? null,
    [workspaces, currentWorkspaceId]
  );

  const refreshUser = useCallback(async () => {
    const response = await api.get('/auth/me');
    setUser(response.data);
    return response.data;
  }, []);


  const loadWorkspaces = useCallback(async () => {
    const response = await api.get('/workspaces');

    const availableWorkspaces = Array.isArray(response.data)
      ? response.data
      : [];

    setWorkspaces(availableWorkspaces);

    const savedWorkspaceId = localStorage.getItem(
      'tasktracker_workspace_id'
    );

    const selectedWorkspace =
      availableWorkspaces.find(
        (workspace) => workspace.i���q�^