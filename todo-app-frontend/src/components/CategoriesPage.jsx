import React, { useCallback, useEffect, useRef, useState } from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';
import ConfirmationDialog from './ConfirmationDialog';

import './CategoriesPage.css';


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


function CategoriesPage() {
  const { currentWorkspace } = useApp();

  const canManageCategories = (
    currentWorkspace?.role === 'owner' ||
    currentWorkspace?.role === 'manager'
  );

  const [categories, setCategories] = useState([]);
  const [categoryName, setCategoryName] = useState('');
  const [editingCategoryId, setEditingCategoryId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [confirmation, setConfirmation] = useState(null);
  const loadRequestId = useRef(0);


  const loadCategories = useCallback(async () => {
    const requestId = ++loadRequestId.current;
    setLoading(true);
    setError('');

    try {
      const response = await api.get('/categories');

      if (requestId !== loadRequestId.current) {
        return;
      }

      setCategories(
 ���q�^