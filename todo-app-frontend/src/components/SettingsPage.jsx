import React, { useEffect, useState } from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';

import './SettingsPage.css';


function getErrorText(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  return 'Не удалось сохранить изменения';
}


function SettingsPage() {
  const {
    user,
    currentWorkspace,
    refreshUser,
    refreshWorkspaces,
  } = useApp();


  const canRenameWorkspace = (
    currentWorkspace?.role === 'owner' ||
    currentWorkspace?.role === 'manager'
  );


  const [displayName, setDisplayName] = useState(
    user?.display_name || ''
  );

  const [workspaceName, setWorkspaceName] = useState(
    currentWorkspace?.name || ''
  );

  const [savingProfile, setSavingProfile] = useState(false);
  const [savingWorkspace, setSavingWorkspace] = useState(false);

  const [error, setError] = useState('');
  const [message, setMessage] = useState('');


  useEffect(() => {
    setDisplayName(user?.display_name || '');
  }, [user?.display_name]);


  useEffect(() => {
    setWorkspaceName(currentWorkspace?.name || '');
  }, [currentWorkspace?.id, currentWorkspace?.name]);


  const handleProfileSubmit = async (event) => {
    event.preventDefault();

    const name = displayName.trim();

    if (!name) {
      return;
    }

    setSavingProfile(true);
    setError('');
    setMessage('');

    try {
      await api.patc���q�^