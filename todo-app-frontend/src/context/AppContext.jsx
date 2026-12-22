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

  if (
    error.code === 'SERVICE_NOT_READY' ||
    error.response?.status === 503
  ) {
    return 'Сервис пока недоступен. Повторите попытку.';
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
        (workspace) => workspace.id === savedWorkspaceId
      ) ??
      availableWorkspaces.find(
        (workspace) => workspace.kind === 'personal'
      ) ??
      availableWorkspaces[0] ??
      null;

    const selectedId = selectedWorkspace?.id ?? null;

    setCurrentWorkspaceId(selectedId);
    setActiveWorkspaceId(selectedId);

    if (selectedId) {
      localStorage.setItem('tasktracker_workspace_id', selectedId);
    } else {
      localStorage.removeItem('tasktracker_workspace_id');
    }

    return availableWorkspaces;
  }, []);


  const loadApp = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      // The bootstrap animation follows the same readiness check used by the
      // backend health endpoint; it does not rely on an arbitrary delay.
      const readinessResponse = await api.get('/health/ready');
      const readiness = readinessResponse.data;

      if (
        readiness?.status !== 'ready' ||
        readiness?.database !== 'ok' ||
        readiness?.cache !== 'ok'
      ) {
        const readinessError = new Error('Backend is not ready');
        readinessError.code = 'SERVICE_NOT_READY';
        throw readinessError;
      }

      const response = await api.get('/auth/me');

      setUser(response.data);

      await loadWorkspaces();
    } catch (requestError) {
      if (requestError.response?.status === 401) {
        setUser(null);
        setWorkspaces([]);
        setCurrentWorkspaceId(null);
        setActiveWorkspaceId(null);
        localStorage.removeItem('tasktracker_workspace_id');
      } else {
        setError(getErrorMessage(requestError));
      }
    } finally {
      setLoading(false);
    }
  }, [loadWorkspaces]);


  useEffect(() => {
    loadApp();
  }, [loadApp]);


  const switchWorkspace = useCallback((workspaceId) => {
    const workspaceExists = workspaces.some(
      (workspace) => workspace.id === workspaceId
    );

    if (!workspaceExists) {
      return;
    }

    setCurrentWorkspaceId(workspaceId);
    setActiveWorkspaceId(workspaceId);

    localStorage.setItem(
      'tasktracker_workspace_id',
      workspaceId
    );
  }, [workspaces]);


  const refreshWorkspaces = useCallback(async (preferredWorkspaceId = null) => {
    const response = await api.get('/workspaces');

    const availableWorkspaces = Array.isArray(response.data)
      ? response.data
      : [];

    setWorkspaces(availableWorkspaces);

    const preferredWorkspace = availableWorkspaces.find(
      (workspace) => workspace.id === preferredWorkspaceId
    );

    const existingWorkspace = availableWorkspaces.find(
      (workspace) => workspace.id === currentWorkspaceId
    );

    const personalWorkspace = availableWorkspaces.find(
      (workspace) => workspace.kind === 'personal'
    );

    const nextWorkspace =
      preferredWorkspace ??
      existingWorkspace ??
      personalWorkspace ??
      availableWorkspaces[0] ??
      null;

    const nextId = nextWorkspace?.id ?? null;

    setCurrentWorkspaceId(nextId);
    setActiveWorkspaceId(nextId);

    if (nextId) {
      localStorage.setItem('tasktracker_workspace_id', nextId);
    } else {
      localStorage.removeItem('tasktracker_workspace_id');
    }

    return availableWorkspaces;
  }, [currentWorkspaceId]);


  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout');
    } finally {
      setUser(null);
      setWorkspaces([]);
      setCurrentWorkspaceId(null);
      setActiveWorkspaceId(null);

      localStorage.removeItem('tasktracker_workspace_id');
    }
  }, []);


  const value = {
    user,
    workspaces,
    currentWorkspace,
    currentWorkspaceId,
    loading,
    error,
    switchWorkspace,
    refreshWorkspaces,
    refreshUser,
    loadApp,
    logout,
  };


  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
}


export function useApp() {
  const context = useContext(AppContext);

  if (context === null) {
    throw new Error(
      'useApp must be used inside AppProvider'
    );
  }

  return context;
}
