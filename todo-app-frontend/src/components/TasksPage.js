import React, { useCallback, useEffect, useMemo, useState } from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';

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

  return new Date(`${value}T00:00:00`).toLocaleDateString('ru-RU');
}


function TasksPage() {
  const {
    user,
    currentWorkspace,
    currentWorkspaceId,
  } = useApp();

  const role = currentWorkspace?.role;

  const canManageTasks = role === 'owner' || role === 'manager';
  const isMember = role === 'member';


  const [tasks, setTasks] = useState([]);
  const [categories, setCategories] = useState([]);
  const [members, setMembers] = useState([]);

  const [form, setForm] = useState(EMPTY_FORM);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);

  const [editingTaskId, setEditingTaskId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [saving, setSaving] = useState(false);
  const [hasMore, setHasMore] = useState(false);

  const [error, setError] = useState('');
  const [message, setMessage] = useState('');


  const categoryMap = useMemo(
    () => new Map(
      categories.map((category) => [category.id, category.name])
    ),
    [categories]
  );

  const memberMap = useMemo(
    () => new Map(
      members.map((member) => [member.user_id, member.display_name])
    ),
    [members]
  );


  const completedCount = tasks.filter(
    (task) => task.completed
  ).length;

  const activeCount = tasks.length - completedCount;


  const resetForm = () => {
    setForm({ ...EMPTY_FORM });
    setEditingTaskId(null);
  };


  const buildQueryParams = useCallback((filterValues, offset = 0) => {
    const params = {
      limit: PAGE_SIZE,
      offset,
    };

    if (filterValues.search.trim()) {
      params.search = filterValues.search.trim();
    }

    if (filterValues.completed !== '') {
      params.completed = filterValues.completed === 'true';
    }

    if (filterValues.priority) {
      params.priority = filterValues.priority;
    }

    if (filterValues.assignee_id) {
      params.assignee_id = filterValues.assignee_id;
    }

    if (filterValues.category_id) {
      params.category_id = filterValues.category_id;
    }

    if (filterValues.due_after) {
      params.due_after = filterValues.due_after;
    }

    if (filterValues.due_before) {
      params.due_before = filterValues.due_before;
    }

    return params;
  }, []);


  const loadTasks = useCallback(async (filterValues = appliedFilters) => {
    setLoading(true);
    setError('');

    try {
      const response = await api.get('/tasks', {
        params: buildQueryParams(filterValues),
      });

      const result = Array.isArray(response.data)
        ? response.data
        : [];

      setTasks(result);
      setHasMore(result.length === PAGE_SIZE);
    } catch (requestError) {
      setError(getErrorText(requestError));
      setTasks([]);
      setHasMore(false);
    } finally {
      setLoading(false);
    }
  }, [appliedFilters, buildQueryParams]);


  const loadReferenceData = useCallback(async () => {
    try {
      const [categoriesResponse, membersResponse] = await Promise.all([
        api.get('/categories'),
        api.get('/workspaces/members'),
      ]);

      setCategories(
        Array.isArray(categoriesResponse.data)
          ? categoriesResponse.data
          : []
      );

      setMembers(
        Array.isArray(membersResponse.data)
          ? membersResponse.data
          : []
      );
    } catch (requestError) {
      setError(getErrorText(requestError));
    }
  }, []);


  useEffect(() => {
    setTasks([]);
    setCategories([]);
    setMembers([]);
    resetForm();

    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });

    setMessage('');
    setError('');

    loadReferenceData();
  }, [currentWorkspaceId, loadReferenceData]);


  useEffect(() => {
    if (currentWorkspaceId) {
      loadTasks(appliedFilters);
    }
  }, [currentWorkspaceId, appliedFilters, loadTasks]);


  const handleFormChange = (event) => {
    const { name, value, type, checked } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };


  const handleFilterChange = (event) => {
    const { name, value } = event.target;

    setFilters((previous) => ({
      ...previous,
      [name]: value,
    }));
  };


  const handleFilterSubmit = (event) => {
    event.preventDefault();
    setAppliedFilters({ ...filters });
    resetForm();
  };


  const handleFilterReset = () => {
    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });
  };


  const handleEdit = (task) => {
    setForm({
      title: task.title,
      description: task.description || '',
      due_date: task.due_date || '',
      priority: task.priority,
      category_id: task.category_id || '',
      assignee_id: task.assignee_id || '',
      completed: task.completed,
    });

    setEditingTaskId(task.id);
    setMessage('');
    setError('');

    window.scrollTo({
      top: 0,
      behavior: 'smooth',
    });
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!form.title.trim()) {
      return;
    }

    const payload = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      due_date: form.due_date || null,
      priority: form.priority,
      category_id: form.category_id || null,
    };

    if (canManageTasks) {
      payload.assignee_id = form.assignee_id || null;
    }

    if (editingTaskId) {
      payload.completed = form.completed;
    }

    setSaving(true);
    setError('');
    setMessage('');

    try {
      if (editingTaskId) {
        await api.patch(`/tasks/${editingTaskId}`, payload);
        setMessage('Задача обновлена');
      } else {
        await api.post('/tasks', payload);
        setMessage('Задача создана');
      }

      resetForm();
      await loadTasks(appliedFilters);
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSaving(false);
    }
  };


  const handleToggleCompleted = async (task) => {
    setError('');
    setMessage('');

    try {
      await api.patch(`/tasks/${task.id}`, {
        completed: !task.completed,
      });

      await loadTasks(appliedFilters);
    } catch (requestError) {
      setError(getErrorText(requestError));
    }
  };


  const handleDelete = async (task) => {
    const confirmed = window.confirm(
      `Удалить задачу «${task.title}»?`
    );

    if (!confirmed) {
      return;
    }

    setError('');
    setMessage('');

    try {
      await api.delete(`/tasks/${task.id}`);

      if (editingTaskId === task.id) {
        resetForm();
      }

      setMessage('Задача удалена');

      await loadTasks(appliedFilters);
    } catch (requestError) {
      setError(getErrorText(requestError));
    }
  };


  const handleLoadMore = async () => {
    setLoadingMore(true);

    try {
      const response = await api.get('/tasks', {
        params: buildQueryParams(
          appliedFilters,
          tasks.length
        ),
      });

      const nextTasks = Array.isArray(response.data)
        ? response.data
        : [];

      setTasks((previous) => [...previous, ...nextTasks]);
      setHasMore(nextTasks.length === PAGE_SIZE);
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setLoadingMore(false);
    }
  };


  const canDeleteTask = (task) => {
    return canManageTasks ||
      (isMember && task.created_by_id === user?.id);
  };


  const canToggleTask = (task) => {
    return canManageTasks ||
      (isMember && task.assignee_id === user?.id);
  };


  if (!currentWorkspace) {
    return null;
  }


  return (
    <div className="tasks-page">
      <section className="tasks-overview">
        <div>
          <p className="eyebrow">WORKSPACE</p>
          <h1>Задачи</h1>
          <p className="page-description">
            Управляйте работой и следите за прогрессом команды.
          </p>
        </div>

        <div className="task-statistics">
          <div className="task-stat">
            <span>Всего</span>
            <strong>{tasks.length}</strong>
          </div>

          <div className="task-stat">
            <span>В работе</span>
            <strong>{activeCount}</strong>
          </div>

          <div className="task-stat">
            <span>Выполнено</span>
            <strong>{completedCount}</strong>
          </div>
        </div>
      </section>


      <section className="task-form-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">
              {editingTaskId ? 'EDIT TASK' : 'NEW TASK'}
            </p>

            <h2>
              {editingTaskId ? 'Редактирование задачи' : 'Новая задача'}
            </h2>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="task-form-grid">
            <label className="field-group field-full">
              <span>Название задачи</span>

              <input
                name="title"
                type="text"
                value={form.title}
                onChange={handleFormChange}
                maxLength={200}
                placeholder="Например, подготовить отчёт"
                required
              />
            </label>


            <label className="field-group field-full">
              <span>Описание</span>

              <textarea
                name="description"
                value={form.description}
                onChange={handleFormChange}
                maxLength={5000}
                rows={3}
                placeholder="Дополнительная информация о задаче"
              />
            </label>


            <label className="field-group">
              <span>Приоритет</span>

              <select
                name="priority"
                value={form.priority}
                onChange={handleFormChange}
              >
                <option value="low">Низкий</option>
                <option value="medium">Средний</option>
                <option value="high">Высокий</option>
              </select>
            </label>


            <label className="field-group">
              <span>Срок выполнения</span>

              <input
                name="due_date"
                type="date"
                value={form.due_date}
                onChange={handleFormChange}
              />
            </label>


            <label className="field-group">
              <span>Категория</span>

              <select
                name="category_id"
                value={form.category_id}
                onChange={handleFormChange}
              >
                <option value="">Без категории</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>


            {canManageTasks && (
              <label className="field-group">
                <span>Исполнитель</span>

                <select
                  name="assignee_id"
                  value={form.assignee_id}
                  onChange={handleFormChange}
                >
                  <option value="">Не назначен</option>

                  {members.map((member) => (
                    <option
                      key={member.user_id}
                      value={member.user_id}
                    >
                      {member.display_name}
                    </option>
                  ))}
                </select>
              </label>
            )}


            {editingTaskId && (
              <label className="task-completed-field">
                <input
                  name="completed"
                  type="checkbox"
                  checked={form.completed}
                  onChange={handleFormChange}
                />

                <span>Задача выполнена</span>
              </label>
            )}
          </div>


          <div className="task-form-actions">
            <button
              className="action-button primary"
              type="submit"
              disabled={saving}
            >
              {saving
                ? 'Сохранение...'
                : editingTaskId
                  ? 'Сохранить изменения'
                  : 'Создать задачу'}
            </button>

            {editingTaskId && (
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


      <section className="task-filters-card">
        <div className="section-heading">
          <div>
            <p className="eyebrow">FIND TASKS</p>
            <h2>Поиск и фильтры</h2>
          </div>
        </div>

        <form onSubmit={handleFilterSubmit}>
          <div className="task-filter-grid">
            <label className="field-group field-full">
              <span>Поиск по названию</span>

              <input
                name="search"
                type="search"
                value={filters.search}
                onChange={handleFilterChange}
                placeholder="Введите название"
              />
            </label>


            <label className="field-group">
              <span>Статус</span>

              <select
                name="completed"
                value={filters.completed}
                onChange={handleFilterChange}
              >
                <option value="">Все задачи</option>
                <option value="false">В работе</option>
                <option value="true">Выполненные</option>
              </select>
            </label>


            <label className="field-group">
              <span>Приоритет</span>

              <select
                name="priority"
                value={filters.priority}
                onChange={handleFilterChange}
              >
                <option value="">Все приоритеты</option>
                <option value="low">Низкий</option>
                <option value="medium">Средний</option>
                <option value="high">Высокий</option>
              </select>
            </label>


            <label className="field-group">
              <span>Категория</span>

              <select
                name="category_id"
                value={filters.category_id}
                onChange={handleFilterChange}
              >
                <option value="">Все категории</option>

                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>


            <label className="field-group">
              <span>Исполнитель</span>

              <select
                name="assignee_id"
                value={filters.assignee_id}
                onChange={handleFilterChange}
              >
                <option value="">Все исполнители</option>

                {members.map((member) => (
                  <option
                    key={member.user_id}
                    value={member.user_id}
                  >
                    {member.display_name}
                  </option>
                ))}
              </select>
            </label>


            <label className="field-group">
              <span>Срок с</span>

              <input
                name="due_after"
                type="date"
                value={filters.due_after}
                onChange={handleFilterChange}
              />
            </label>


            <label className="field-group">
              <span>Срок по</span>

              <input
                name="due_before"
                type="date"
                value={filters.due_before}
                onChange={handleFilterChange}
              />
            </label>
          </div>


          <div className="task-form-actions">
            <button className="action-button primary" type="submit">
              Применить фильтры
            </button>

            <button
              className="action-button secondary"
              type="button"
              onClick={handleFilterReset}
            >
              Сбросить
            </button>
          </div>
        </form>
      </section>


      <section className="task-list-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">YOUR WORK</p>
            <h2>Список задач</h2>
          </div>

          <button
            className="action-button secondary"
            type="button"
            onClick={() => loadTasks(appliedFilters)}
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
          <div className="tasks-empty">
            Загружаем задачи...
          </div>
        ) : tasks.length === 0 ? (
          <div className="tasks-empty">
            <strong>Задач пока нет</strong>
            <p>
              Создайте первую задачу или измените фильтры поиска.
            </p>
          </div>
        ) : (
          <div className="task-list">
            {tasks.map((task) => (
              <article
                key={task.id}
                className={
                  task.completed
                    ? 'task-card-item completed'
                    : 'task-card-item'
                }
              >
                <button
                  className={
                    task.completed
                      ? 'task-status-button checked'
                      : 'task-status-button'
                  }
                  type="button"
                  disabled={!canToggleTask(task)}
                  onClick={() => handleToggleCompleted(task)}
                  aria-label={
                    task.completed
                      ? 'Вернуть задачу в работу'
                      : 'Отметить задачу выполненной'
                  }
                >
                  {task.completed ? '✓' : ''}
                </button>


                <div className="task-card-main">
                  <div className="task-card-title-row">
                    <h3>{task.title}</h3>

                    <span className={`priority-badge ${task.priority}`}>
                      {task.priority === 'high'
                        ? 'Высокий'
                        : task.priority === 'low'
                          ? 'Низкий'
                          : 'Средний'}
                    </span>
                  </div>


                  {task.description && (
                    <p className="task-description">
                      {task.description}
                    </p>
                  )}


                  <div className="task-metadata">
                    {task.category_id && (
                      <span>
                        Категория: {categoryMap.get(task.category_id) || 'Без названия'}
                      </span>
                    )}

                    {task.assignee_id && (
                      <span>
                        Исполнитель: {memberMap.get(task.assignee_id) || 'Участник'}
                      </span>
                    )}

                    {task.due_date && (
                      <span>
                        Срок: {formatDate(task.due_date)}
                      </span>
                    )}
                  </div>


                  <div className="task-card-footer">
                    <span className="task-status-label">
                      {task.completed ? 'Выполнена' : 'В работе'}
                    </span>

                    <div className="task-card-actions">
                      {canManageTasks && (
                        <button
                          className="text-button"
                          type="button"
                          onClick={() => handleEdit(task)}
                        >
                          Изменить
                        </button>
                      )}

                      {canDeleteTask(task) && (
                        <button
                          className="text-button danger"
                          type="button"
                          onClick={() => handleDelete(task)}
                        >
                          Удалить
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}


        {!loading && hasMore && (
          <div className="load-more-wrapper">
            <button
              className="action-button secondary"
              type="button"
              disabled={loadingMore}
              onClick={handleLoadMore}
            >
              {loadingMore ? 'Загрузка...' : 'Загрузить ещё'}
            </button>
          </div>
        )}
      </section>
    </div>
  );
}


export default TasksPage;