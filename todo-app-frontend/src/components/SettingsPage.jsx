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
      await api.patch('/auth/me', {
        display_name: name,
      });

      await refreshUser();

      setMessage('Профиль обновлён');
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSavingProfile(false);
    }
  };


  const handleWorkspaceSubmit = async (event) => {
    event.preventDefault();

    const name = workspaceName.trim();

    if (!name || !currentWorkspace) {
      return;
    }

    setSavingWorkspace(true);
    setError('');
    setMessage('');

    try {
      await api.patch('/workspaces/current', {
        name,
      });

      await refreshWorkspaces(currentWorkspace.id);

      setMessage('Рабочее пространство переименовано');
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSavingWorkspace(false);
    }
  };


  if (!currentWorkspace) {
    return null;
  }


  return (
    <div className="settings-page">
      <section className="settings-overview">
        <p className="eyebrow">Настройки</p>
        <h1>Настройки</h1>
        <p className="page-description">
          Управляйте профилем и параметрами рабочего пространства.
        </p>
      </section>


      {error && (
        <div className="page-alert error" role="alert">
          {error}
        </div>
      )}

      {message && (
        <div className="page-alert success" role="status">
          {message}
        </div>
      )}


      <section className="settings-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Аккаунт</p>
            <h2>Профиль пользователя</h2>
          </div>
        </div>


        <div className="settings-profile">
          <div className="settings-avatar">
            {user?.avatar_url ? (
              <img
                src={user.avatar_url}
                alt=""
                referrerPolicy="no-referrer"
              />
            ) : (
              (user?.display_name?.[0] || 'U').toUpperCase()
            )}
          </div>

          <div className="settings-profile-details">
            <strong>{user?.display_name}</strong>

            <span>
              {user?.telegram_username
                ? `@${user.telegram_username}`
                : 'Аккаунт Telegram'}
            </span>
          </div>
        </div>


        <form onSubmit={handleProfileSubmit}>
          <label className="field-group">
            <span>Отображаемое имя</span>

            <input
              type="text"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              maxLength={255}
              required
            />
          </label>

          <div className="settings-actions">
            <button
              className="action-button primary"
              type="submit"
              disabled={savingProfile || !displayName.trim()}
            >
              {savingProfile ? 'Сохранение...' : 'Сохранить профиль'}
            </button>
          </div>
        </form>
      </section>


      <section className="settings-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Рабочее пространство</p>
            <h2>Рабочее пространство</h2>
          </div>
        </div>


        <div className="workspace-settings-info">
          <div>
            <span>Тип пространства</span>
            <strong>
              {currentWorkspace.kind === 'personal'
                ? 'Личное'
                : 'Групповое'}
            </strong>
          </div>

          <div>
            <span>Ваша роль</span>
            <strong>{currentWorkspace.role}</strong>
          </div>
        </div>


        {canRenameWorkspace ? (
          <form onSubmit={handleWorkspaceSubmit}>
            <label className="field-group">
              <span>Название пространства</span>

              <input
                type="text"
                value={workspaceName}
                onChange={(event) => setWorkspaceName(event.target.value)}
                maxLength={120}
                required
              />
            </label>

            <div className="settings-actions">
              <button
                className="action-button primary"
                type="submit"
                disabled={savingWorkspace || !workspaceName.trim()}
              >
                {savingWorkspace
                  ? 'Сохранение...'
                  : 'Переименовать пространство'}
              </button>
            </div>
          </form>
        ) : (
          <p className="settings-readonly">
            Изменять название пространства может только владелец или менеджер.
          </p>
        )}
      </section>
    </div>
  );
}


export default SettingsPage;