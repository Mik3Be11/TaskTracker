import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';
import Icon from './Icon';
import ConfirmationDialog from './ConfirmationDialog';

import './TasksPage.css';


const PAGE_SIZE = 50;

const EMPTY_FORM = {
  title: '',
  description: '',
  due_date: '',
  priority: 'medium',
  category_id: '',
  assignee_id: '',
  completed: false,
};

const EMPTY_FILTERS = {
  search: '',
  completed: '',
  priority: '',
  assignee_id: '',
  category_id: '',
  due_after: '',
  due_before: '',
};

const EMPTY_SUMMARY = {
  total: 0,
  active: 0,
  completed: 0,
};


function getErrorText(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item?.msg ?? item).join(', ');
  }

  return 'Не удалось выполнить запрос';
}


function formatDate(value) {
  if (!value) {
    return null;
  }

  return new Date(`${value}T00:00:00`).toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'short',
  });
}


function isOverdue(task) {
  if (!task.due_date || task.completed) {
    return false;
  }

  const due = new Date(`${task.due_date}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  return due < today;
}


function TasksPage() {
  const {
    user,
    currentWorkspace,
    currentWorkspaceId,
  } = useApp();
���q�^