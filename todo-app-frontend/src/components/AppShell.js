import React, { useState } from 'react';

import { useApp } from '../context/AppContext';

import TasksPage from './TasksPage';

import CategoriesPage from './CategoriesPage';

import TeamPage from './TeamPage';

import SettingsPage from './SettingsPage';


const navigationItems = [
  {
    id: 'tasks',
    label: 'Задачи',
    symbol: '▦',
  },
  {
    id: 'categories',
    label: 'Категории',
    symbol: '◇',
  },
  {
    id: 'team',
    label: 'Команда',
    symbol: '◎',
  },
    {
      id: 'settings',
      label: 'Настройки',
      symbol: '⚙',
    },
];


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
    try {
      await logout();
    } catch (error) {
      console.error('Logout request failed:', error);
    }
  };


  const userInitial = (
    user?.display_name?.trim()?.[0] || 'U'
  ).toUpperCase();


const renderContent = () => {
  if (!currentWorkspace) {
    return (
      <section className="content-card">
        <h1>Рабочее пространство не найдено</h1>
        <p>
          У аккаунта пока нет доступных рабочих пространств.
        </p>
      </section>
    );
  }

  if (activeSection === 'tasks') {
      return <TasksPage />;
  }

  if (activeSection === 'categories') {
      return <CategoriesPage />;
  }

  if (activeSection === 'team') {
      return <TeamPage />;
  }

  if (activeSection === 'settings') {
      return <SettingsPage />;
  }

  const sectionNames = {
    categories: 'Категории',
    team: 'Команда',
  };

  return (
    <section className="content-card">
      <div className="page-heading">
        <div>
          <p className="eyebrow">{currentWorkspace.name}</p>
          <h1>{sectionNames[activeSection]}</h1>
        </div>

        <span className="role-badge">
          {currentWorkspace.role}
        </span>
      </div>

      <div className="empty-section">
        <p>
          Раздел «{sectionNames[activeSection]}»
          подключим следующим этапом.
        </p>
      </div>
    </section>
  );
};


  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark">T</div>
          <span>TaskTracker</span>
        </div>

        <div className="sidebar-section-label">
          WORKSPACE
        </div>

        <div className="sidebar-workspace">
          {currentWorkspace?.name || 'Нет пространства'}
        </div>

        <div className="sidebar-section-label">
          MENU
        </div>

        <nav className="main-navigation">
          {navigationItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={
                activeSection === item.id
                  ? 'nav-item active'
                  : 'nav-item'
              }
              onClick={() => setActiveSection(item.id)}
            >
              <span className="nav-symbol" aria-hidden="true">
                {item.symbol}
              </span>

              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <span className="sidebar-user-name">
            {user?.display_name}
          </span>

          <span className="sidebar-user-role">
            {currentWorkspace?.role}
          </span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-context">
            <span>Рабочая область</span>
            <span className="context-divider">/</span>
            <strong>
              {currentWorkspace?.name || 'Не выбрана'}
            </strong>
          </div>

          <div className="topbar-actions">
            <label className="workspace-select-label">
              <span className="sr-only">
                Выбрать рабочее пространство
              </span>

              <select
                value={currentWorkspaceId || ''}
                onChange={(event) => {
                  switchWorkspace(event.target.value);
                }}
                disabled={workspaces.length === 0}
              >
                {workspaces.map((workspace) => (
                  <option
                    key={workspace.id}
                    value={workspace.id}
                  >
                    {workspace.name}
                  </option>
                ))}
              </select>
            </label>

            <div className="profile-menu-wrapper">
              <button
                className="profile-button"
                type="button"
                aria-expanded={profileMenuOpen}
                aria-label="Меню профиля"
                onClick={() => {
                  setProfileMenuOpen((open) => !open);
                }}
              >
                {user?.avatar_url ? (
                  <img
                    src={user.avatar_url}
                    alt=""
                    referrerPolicy="no-referrer"
                  />
                ) : (
                  <span>{userInitial}</span>
                )}
              </button>

              {profileMenuOpen && (
                <div className="profile-dropdown">
                  <div className="profile-dropdown-user">
                    <strong>{user?.display_name}</strong>

                    {user?.telegram_username && (
                      <span>
                        @{user.telegram_username}
                      </span>
                    )}
                  </div>

                  <div className="dropdown-divider" />

                  <button
                    className="dropdown-action"
                    type="button"
                    onClick={handleLogout}
                  >
                    Выйти из аккаунта
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <div className="page-container">
          {renderContent()}
        </div>
      </main>
    </div>
  );
}

export default AppShell;