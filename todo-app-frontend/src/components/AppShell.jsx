import React, { useState } from 'react';

import { useApp } from '../context/AppContext';

import TasksPage from './TasksPage';
import CategoriesPage from './CategoriesPage';
import TeamPage from './TeamPage';
import SettingsPage from './SettingsPage';
import Icon from './Icon';


const navigationItems = [
  { id: 'tasks', label: 'Задачи', icon: 'tasks' },
  { id: 'categories', label: 'Категории', icon: 'categories' },
  { id: 'team', label: 'Команда', icon: 'team' },
  { id: 'settings', label: 'Настройки', icon: 'settings' },
];

const sectionTitles = {
  tasks: 'Задачи',
  categories: 'Категории',
  team: 'Команда',
  settings: 'Настройки',
};

const roleLabels = {
  owner: 'Владелец',
  manager: 'Менеджер',
  member: 'Участник',
};


function Avatar({ user, size = 'medium' }) {
  const initial = (user?.display_name?.trim()?.[0] || 'U').toUpperCase();

  return (
    <span className={`avatar avatar-${size}`}>
      {user?.avatar_url ? (
        <img
          src={user.avatar_url}
          alt=""
          referrerPolicy="no-referrer"
        />
      ) : (
        initial
      )}
    </span>
  );
}


function AppShell() {
  const {
    user,
    workspaces,
    currentWorkspace,
    currentWorkspaceId,
    switchWorkspace,
    logout,
  } = useApp();

  const [activeSection, setActiveSection] = useState('tasks');
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);

  const handleLogout = async () => {
    setProfileMenuOpen(false);
    try {
      await logout();
    } catch (error) {
      console.error('Logout request failed:', error);
    }
  };

  const openSettings = () => {
    setActiveSection('settings');
    setProfileMenuOpen(false);
  };

  const renderContent = () => {
    if (!currentWorkspace) {
      return (
        <section className="empty-workspace">
          <div className="empty-workspace-mark">
            <Icon name="tasks" size={22} />
          </div>
          <h1>Рабочее пространство не найдено</h1>
          <p>У аккаунта пока нет доступных пространств. Обновите список или войдите снова.</p>
        </section>
      );
    }

    switch (activeSection) {
      case 'tasks':
        return <TasksPage />;
      case 'categories':
        return <CategoriesPage />;
      case 'team':
        return <TeamPage />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <TasksPage />;
    }
  };

  return (
    <div className="app-layout">
      <a className="skip-link" href="#main-content">Перейти к содержимому</a>
      <aside className="sidebar">
        <nav className="main-navigation" aria-label="Основная навигация">
          {navigationItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={activeSection === item.id ? 'nav-item active' : 'nav-item'}
              aria-current={activeSection === item.id ? 'page' : undefined}
              onClick={() => setActiveSection(item.id)}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
              {activeSection === item.id && <span className="nav-active-indicator" />}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />

        <div className="sidebar-account">
          <Avatar user={user} />
          <div className="sidebar-account-info">
            <strong>{user?.display_name}</strong>
            <span>{roleLabels[currentWorkspace?.role] || 'Участник'}</span>
          </div>
          <button
            type="button"
            className="sidebar-account-action"
            aria-label="Открыть настройки профиля"
            onClick={openSettings}
          >
            <Icon name="settings" size={17} />
          </button>
        </div>
      </aside>

      <main className="main-area" id="main-content" tabIndex="-1">
        <header className="topbar">
          <div className="topbar-actions">
            <label className="workspace-select-label">
              <span className="sr-only">Выбрать рабочее пространство</span>
              <span className="workspace-select-kind">
                {currentWorkspace?.kind === 'personal' ? 'Личное' : 'Команда'}
              </span>
              <select
                value={currentWorkspaceId || ''}
                onChange={(event) => switchWorkspace(event.target.value)}
                disabled={workspaces.length === 0}
                aria-label="Выбрать рабочее пространство"
              >
                {workspaces.map((workspace) => (
                  <option key={workspace.id} value={workspace.id}>
                    {workspace.name}
                  </option>
                ))}
              </select>
              <Icon name="chevronDown" size={15} />
            </label>

            <div className="profile-menu-wrapper">
              <button
                className="profile-trigger"
                type="button"
                aria-expanded={profileMenuOpen}
                aria-haspopup="menu"
                onClick={() => setProfileMenuOpen((open) => !open)}
              >
                <Avatar user={user} />
                <span className="profile-trigger-name">{user?.display_name}</span>
                <Icon name="chevronDown" size={15} />
              </button>

              {profileMenuOpen && (
                <>
                  <button
                    className="menu-dismiss"
                    type="button"
                    aria-label="Закрыть меню"
                    onClick={() => setProfileMenuOpen(false)}
                  />
                  <div className="profile-dropdown" role="menu">
                    <div className="profile-dropdown-user">
                      <Avatar user={user} size="large" />
                      <div>
                        <strong>{user?.display_name}</strong>
                        <span>
                          {user?.telegram_username
                            ? `@${user.telegram_username}`
                            : 'Аккаунт Telegram'}
                        </span>
                      </div>
                    </div>
                    <div className="dropdown-divider" />
                    <button
                      className="dropdown-action"
                      type="button"
                      role="menuitem"
                      onClick={openSettings}
                    >
                      <Icon name="settings" size={17} />
                      Настройки профиля
                    </button>
                    <button
                      className="dropdown-action logout-action"
                      type="button"
                      role="menuitem"
                      onClick={handleLogout}
                    >
                      <Icon name="logout" size={17} />
                      Выйти из аккаунта
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </header>

        <div className="page-container">
          {renderContent()}
        </div>
      </main>

      <nav className="mobile-navigation" aria-label="Основная навигация">
        {navigationItems.map((item) => (
          <button
            key={item.id}
            type="button"
            className={activeSection === item.id ? 'mobile-nav-item active' : 'mobile-nav-item'}
            aria-current={activeSection === item.id ? 'page' : undefined}
            onClick={() => setActiveSection(item.id)}
          >
            <Icon name={item.icon} size={19} />
            <span>{item.label}</span>
          </button>
        ))}
      </nav>
    </div>
  );
}

export default AppShell;
