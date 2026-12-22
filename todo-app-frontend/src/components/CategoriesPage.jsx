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
        Array.isArray(response.data) ? response.data : []
      );
    } catch (requestError) {
      if (requestId !== loadRequestId.current) {
        return;
      }

      setError(getErrorText(requestError));
      setCategories([]);
    } finally {
      if (requestId === loadRequestId.current) {
        setLoading(false);
      }
    }
  }, []);


  useEffect(() => {
    setCategories([]);
    setCategoryName('');
    setEditingCategoryId(null);
    setMessage('');

    loadCategories();
  }, [currentWorkspace?.id, loadCategories]);


  const resetForm = () => {
    setCategoryName('');
    setEditingCategoryId(null);
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    const name = categoryName.trim();

    if (!name || !canManageCategories) {
      return;
    }

    setSaving(true);
    setError('');
    setMessage('');

    try {
      if (editingCategoryId) {
        await api.patch(
          `/categories/${editingCategoryId}`,
          { name }
        );

        setMessage('Категория обновлена');
      } else {
        await api.post('/categories', { name });

        setMessage('Категория создана');
      }

      resetForm();
      await loadCategories();
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSaving(false);
    }
  };


  const handleEdit = (category) => {
    setCategoryName(category.name);
    setEditingCategoryId(category.id);
    setMessage('');
    setError('');
  };


  const handleDelete = (category) => {
    setConfirmation({
      eyebrow: 'Удаление категории',
      title: 'Удалить категорию?',
      description: `Категория «${category.name}» будет удалена. Связанные задачи сохранятся, но останутся без категории.`,
      confirmLabel: 'Удалить категорию',
      danger: true,
      onConfirm: async () => {
        setError('');
        setMessage('');

        try {
          await api.delete(`/categories/${category.id}`);

          if (editingCategoryId === category.id) {
            resetForm();
          }

          setMessage('Категория удалена');
          await loadCategories();
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  if (!currentWorkspace) {
    return null;
  }


  return (
    <div className="categories-page">
      <section className="categories-overview">
        <div>
          <p className="eyebrow">Рабочее пространство</p>
          <h1>Категории</h1>
          <p className="page-description">
            Группируйте задачи и поддерживайте порядок в работе.
          </p>
        </div>

        <div className="categories-count">
          <span>Всего категорий</span>
          <strong>{categories.length}</strong>
        </div>
      </section>


      {canManageCategories && (
        <section className="category-editor-card">
          <div className="section-heading">
            <div>
              <p className="eyebrow">
                {editingCategoryId ? 'EDIT CATEGORY' : 'NEW CATEGORY'}
              </p>

              <h2>
                {editingCategoryId
                  ? 'Переименовать категорию'
                  : 'Создать категорию'}
              </h2>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <label className="field-group">
              <span>Название</span>

              <input
                type="text"
                value={categoryName}
                onChange={(event) => setCategoryName(event.target.value)}
                maxLength={200}
                placeholder="Например, Работа или Личное"
                required
              />
            </label>

            <div className="category-form-actions">
              <button
                className="action-button primary"
                type="submit"
                disabled={saving || !categoryName.trim()}
              >
                {saving
                  ? 'Сохранение...'
                  : editingCategoryId
                    ? 'Сохранить'
                    : 'Создать категорию'}
              </button>

              {editingCategoryId && (
                <button
                  className="action-button secondary"
                  type="button"
                  onClick={resetForm}
                >
                  Отменить
                </button>
              )}
            </div>
          </form>
        </section>
      )}


      <section className="category-list-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">ORGANIZATION</p>
            <h2>Список категорий</h2>
          </div>

          <button
            className="action-button secondary"
            type="button"
            onClick={loadCategories}
          >
            Обновить
          </button>
        </div>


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


        {loading ? (
          <div className="categories-empty">
            Загружаем категории...
          </div>
        ) : categories.length === 0 ? (
          <div className="categories-empty">
            <strong>Категорий пока нет</strong>
            <p>
              {canManageCategories
                ? 'Создайте первую категорию, чтобы организовать задачи.'
                : 'В этом пространстве ещё не созданы категории.'}
            </p>
          </div>
        ) : (
          <div className="category-list">
            {categories.map((category) => (
              <article
                className="category-card"
                key={category.id}
              >
                <div className="category-icon" aria-hidden="true">
                  ◇
                </div>

                <div className="category-info">
                  <h3>{category.name}</h3>
                  <span>Категория рабочего пространства</span>
                </div>

                {canManageCategories && (
                  <div className="category-actions">
                    <button
                      className="text-button"
                      type="button"
                      onClick={() => handleEdit(category)}
                    >
                      Изменить
                    </button>

                    <button
                      className="text-button danger"
                      type="button"
                      onClick={() => handleDelete(category)}
                    >
                      Удалить
                    </button>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
      {confirmation && (
        <ConfirmationDialog
          {...confirmation}
          open
          onClose={() => setConfirmation(null)}
        />
      )}
    </div>
  );
}


export default CategoriesPage;