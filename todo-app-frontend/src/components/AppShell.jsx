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

  const ���q�^