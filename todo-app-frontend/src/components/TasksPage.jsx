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
  const [formOpen, setFormOpen] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);

  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [saving, setSaving] = useState(false);
  const [hasMore, setHasMore] = useState(false);

  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [confirmation, setConfirmation] = useState(null);

  const requestSequence = useRef({
    tasks: 0,
    reference: 0,
  });


  const categoryMap = useMemo(
    () => new Map(categories.map((category) => [category.id, category.name])),
    [categories]
  );

  const memberMap = useMemo(
    () => new Map(members.map((member) => [member.user_id, member.display_name])),
    [members]
  );

  const activeFilterCount = useMemo(
    () => Object.entries(appliedFilters).filter(
      ([key, value]) => key !== 'search' && key !== 'completed' && value !== ''
    ).length,
    [appliedFilters]
  );

  const activeTaskView = appliedFilters.completed === 'true'
    ? 'completed'
    : appliedFilters.completed === 'false'
      ? 'active'
      : 'all';

  const groupedTasks = useMemo(() => {
    const now = new Date();
    const today = [
      now.getFullYear(),
      String(now.getMonth() + 1).padStart(2, '0'),
      String(now.getDate()).padStart(2, '0'),
    ].join('-');

    const active = tasks.filter((task) => !task.completed);
    const completed = tasks.filter((task) => task.completed);

    return [
      {
        id: 'overdue',
        title: 'Просрочено',
        items: active.filter(isOverdue),
      },
      {
        id: 'today',
        title: 'Сегодня',
        items: active.filter((task) => task.due_date === today),
      },
      {
        id: 'upcoming',
        title: 'Предстоящие',
        items: active
          .filter((task) => task.due_date && task.due_date > today && !isOverdue(task))
          .sort((a, b) => a.due_date.localeCompare(b.due_date)),
      },
      {
        id: 'undated',
        title: 'Без срока',
        items: active.filter((task) => !task.due_date),
      },
      {
        id: 'completed',
        title: 'Выполнено',
        items: completed,
      },
    ].filter((group) => group.items.length > 0);
  }, [tasks]);


  const resetForm = () => {
    setForm({ ...EMPTY_FORM });
    setEditingTaskId(null);
    setFormOpen(false);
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
    const requestId = ++requestSequence.current.tasks;
    setLoading(true);
    setError('');

    try {
      const response = await api.get('/tasks', {
        params: buildQueryParams(filterValues),
      });

      if (requestId !== requestSequence.current.tasks) {
        return;
      }

      const result = Array.isArray(response.data) ? response.data : [];
      setTasks(result);
      setHasMore(result.length === PAGE_SIZE);
    } catch (requestError) {
      if (requestId !== requestSequence.current.tasks) {
        return;
      }

      setError(getErrorText(requestError));
      setTasks([]);
      setHasMore(false);
    } finally {
      if (requestId === requestSequence.current.tasks) {
        setLoading(false);
      }
    }
  }, [appliedFilters, buildQueryParams]);



  const loadReferenceData = useCallback(async () => {
    const requestId = ++requestSequence.current.reference;

    try {
      const [categoriesResponse, membersResponse] = await Promise.all([
        api.get('/categories'),
        api.get('/workspaces/members'),
      ]);

      if (requestId !== requestSequence.current.reference) {
        return;
      }

      setCategories(
        Array.isArray(categoriesResponse.data) ? categoriesResponse.data : []
      );

      setMembers(
        Array.isArray(membersResponse.data) ? membersResponse.data : []
      );
    } catch (requestError) {
      if (requestId === requestSequence.current.reference) {
        setError(getErrorText(requestError));
      }
    }
  }, []);


  useEffect(() => {
    setTasks([]);
    setCategories([]);
    setMembers([]);
    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });
    setForm({ ...EMPTY_FORM });
    setEditingTaskId(null);
    setFormOpen(false);
    setFiltersOpen(false);
    setMessage('');
    setError('');

    if (currentWorkspaceId) {
      loadReferenceData();
    }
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
  };


  const handleFilterReset = () => {
    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });
  };


  const handleTaskViewChange = (view) => {
    const completed = view === 'all' ? '' : view === 'active' ? 'false' : 'true';

    setFilters((previous) => ({
      ...previous,
      completed,
    }));
    setAppliedFilters((previous) => ({
      ...previous,
      completed,
    }));
    setMessage('');
    setError('');
  };





  const openCreateForm = () => {
    setForm({ ...EMPTY_FORM });
    setEditingTaskId(null);
    setFormOpen(true);
    setMessage('');
    setError('');

    window.scrollTo({ top: 0, behavior: 'smooth' });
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
    setFormOpen(true);
    setMessage('');
    setError('');

    window.scrollTo({ top: 0, behavior: 'smooth' });
  };


  const refreshTaskData = async () => {
    await loadTasks(appliedFilters);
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
        setMessage('Изменения сохранены');
      } else {
        await api.post('/tasks', payload);
        setMessage('Задача добавлена');
      }

      resetForm();
      await refreshTaskData();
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

      await refreshTaskData();
    } catch (requestError) {
      setError(getErrorText(requestError));
    }
  };


  const handleDelete = (task) => {
    setConfirmation({
      eyebrow: 'Удаление задачи',
      title: 'Удалить эту задачу?',
      description: `«${task.title}» будет удалена из рабочего пространства. Это действие нельзя отменить.`,
      confirmLabel: 'Удалить задачу',
      danger: true,
      onConfirm: async () => {
        setError('');
        setMessage('');

        try {
          await api.delete(`/tasks/${task.id}`);

          if (editingTaskId === task.id) {
            resetForm();
          }

          setMessage('Задача удалена');
          await refreshTaskData();
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  const handleLoadMore = async () => {
    const requestId = ++requestSequence.current.tasks;
    const offset = tasks.length;

    setLoadingMore(true);

    try {
      const response = await api.get('/tasks', {
        params: buildQueryParams(appliedFilters, offset),
      });

      if (requestId !== requestSequence.current.tasks) {
        return;
      }

      const nextTasks = Array.isArray(response.data) ? response.data : [];

      setTasks((previous) => [...previous, ...nextTasks]);
      setHasMore(nextTasks.length === PAGE_SIZE);
    } catch (requestError) {
      if (requestId === requestSequence.current.tasks) {
        setError(getErrorText(requestError));
      }
    } finally {
      if (requestId === requestSequence.current.tasks) {
        setLoadingMore(false);
      }
    }
  };


  const canDeleteTask = (task) => (
    canManageTasks || (isMember && task.created_by_id === user?.id)
  );

  const canToggleTask = (task) => (
    canManageTasks || (isMember && task.assignee_id === user?.id)
  );


  if (!currentWorkspace) {
    return null;
  }


  return (
    <div className="tasks-page">
      <header className="tasks-page-header">
        <h1>Задачи</h1>
        <button
          className="action-button primary task-create-button"
          type="button"
          aria-label="Новая задача"
          title="Новая задача"
          onClick={openCreateForm}
        >
          <Icon name="plus" size={19} />
        </button>
      </header>


      {error && (
        <div className="page-alert error" role="alert">{error}</div>
      )}
      {message && (
        <div className="page-alert success" role="status">{message}</div>
      )}


      {formOpen && (
        <section className="task-form-card">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{editingTaskId ? 'РЕДАКТИРОВАНИЕ' : 'НОВАЯ ЗАДАЧА'}</p>
              <h2>{editingTaskId ? 'Обновить задачу' : 'Добавить задачу'}</h2>
            </div>
            <button
              className="text-button"
              type="button"
              onClick={resetForm}
            >
              Закрыть
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="task-form-grid">
              <label className="field-group field-full">
                <span>Название</span>
                <input
                  name="title"
                  type="text"
                  value={form.title}
                  onChange={handleFormChange}
                  maxLength={200}
                  placeholder="Что нужно сделать?"
                  required
                  autoFocus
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
                  placeholder="Контекст, детали или ожидаемый результат"
                />
              </label>

              <label className="field-group">
                <span>Приоритет</span>
                <select name="priority" value={form.priority} onChange={handleFormChange}>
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
                <select name="category_id" value={form.category_id} onChange={handleFormChange}>
                  <option value="">Без категории</option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>{category.name}</option>
                  ))}
                </select>
              </label>

              {canManageTasks && (
                <label className="field-group">
                  <span>Исполнитель</span>
                  <select name="assignee_id" value={form.assignee_id} onChange={handleFormChange}>
                    <option value="">Не назначен</option>
                    {members.map((member) => (
                      <option key={member.user_id} value={member.user_id}>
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
              <button className="action-button primary" type="submit" disabled={saving}>
                {saving ? 'Сохранение...' : editingTaskId ? 'Сохранить изменения' : 'Добавить задачу'}
              </button>
              <button className="action-button secondary" type="button" onClick={resetForm}>
                Отмена
              </button>
            </div>
          </form>
        </section>
      )}


      <section className="task-list-toolbar" aria-label="Управление задачами">
        <div className="task-view-tabs" role="tablist" aria-label="Состояние задач">
          <button
            className={activeTaskView === 'all' ? 'task-view-tab active' : 'task-view-tab'}
            type="button"
            role="tab"
            aria-selected={activeTaskView === 'all'}
            onClick={() => handleTaskViewChange('all')}
          >
            Все
          </button>
          <button
            className={activeTaskView === 'active' ? 'task-view-tab active' : 'task-view-tab'}
            type="button"
            role="tab"
            aria-selected={activeTaskView === 'active'}
            onClick={() => handleTaskViewChange('active')}
          >
            В работе
          </button>
          <button
            className={activeTaskView === 'completed' ? 'task-view-tab active' : 'task-view-tab'}
            type="button"
            role="tab"
            aria-selected={activeTaskView === 'completed'}
            onClick={() => handleTaskViewChange('completed')}
          >
            Выполненные
          </button>
        </div>

        <div className="task-toolbar-right">
          <form
            className="task-toolbar-left"
            onSubmit={handleFilterSubmit}
            role="search"
          >
            <label className="task-search">
              <Icon name="search" size={17} />
              <span className="sr-only">Поиск задач</span>
              <input
                type="search"
                name="search"
                value={filters.search}
                onChange={handleFilterChange}
                placeholder="Поиск задач"
              />
            </label>
          </form>

          <button
            className={filtersOpen || activeFilterCount > 0 ? 'task-tool-button active' : 'task-tool-button'}
            type="button"
            aria-label="Фильтры"
            title="Фильтры"
            aria-expanded={filtersOpen}
            onClick={() => setFiltersOpen((open) => !open)}
          >
            <Icon name="filter" size={18} />
            {activeFilterCount > 0 && <span className="filter-active-indicator" aria-hidden="true" />}
          </button>

          <button
            className="task-tool-button"
            type="button"
            aria-label="Обновить список задач"
            title="Обновить"
            onClick={refreshTaskData}
          >
            <Icon name="refresh" size={18} />
          </button>
        </div>
      </section>


      {filtersOpen && (
        <section className="task-filters-card">
          <div className="section-heading">
            <div>
              <h2>Фильтры</h2>
            </div>
          </div>

          <form className="task-filter-form" onSubmit={handleFilterSubmit}>
            <div className="task-filter-grid">
              <label className="field-group">
                <span>Приоритет</span>
                <select name="priority" value={filters.priority} onChange={handleFilterChange}>
                  <option value="">Любой</option>
                  <option value="low">Низкий</option>
                  <option value="medium">Средний</option>
                  <option value="high">Высокий</option>
                </select>
              </label>

              <label className="field-group">
                <span>Категория</span>
                <select name="category_id" value={filters.category_id} onChange={handleFilterChange}>
                  <option value="">Все категории</option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>{category.name}</option>
                  ))}
                </select>
              </label>

              <label className="field-group">
                <span>Исполнитель</span>
                <select name="assignee_id" value={filters.assignee_id} onChange={handleFilterChange}>
                  <option value="">Все исполнители</option>
                  {members.map((member) => (
                    <option key={member.user_id} value={member.user_id}>
                      {member.display_name}
                    </option>
                  ))}
                </select>
              </label>

              <label className="field-group">
                <span>Срок с</span>
                <input name="due_after" type="date" value={filters.due_after} onChange={handleFilterChange} />
              </label>

              <label className="field-group">
                <span>Срок по</span>
                <input name="due_before" type="date" value={filters.due_before} onChange={handleFilterChange} />
              </label>
            </div>

            <div className="task-form-actions">
              <button className="action-button primary" type="submit">Применить</button>
              <button className="action-button secondary" type="button" onClick={handleFilterReset}>
                Сбросить
              </button>
            </div>
          </form>
        </section>
      )}


      <section className="task-list-section" aria-label="Список задач">
        {loading ? (
          <div className="tasks-loading" aria-label="Загрузка задач">
            <div className="loading-spinner" />
          </div>
        ) : groupedTasks.length === 0 ? (
          <div className="tasks-empty">
            <strong>{activeFilterCount || filters.search ? 'Ничего не найдено' : 'Пока нет задач'}</strong>
            {!activeFilterCount && !filters.search && (
              <button
                className="action-button primary task-empty-create"
                type="button"
                aria-label="Добавить первую задачу"
                onClick={openCreateForm}
              >
                <Icon name="plus" size={18} />
              </button>
            )}
          </div>
        ) : (
          <div className="task-groups">
            {groupedTasks.map((group) => (
              <section className="task-group" key={group.id}>
                <h2 className="task-group-title">{group.title}</h2>
                <div className="task-list">
                  {group.items.map((task) => {
                    const overdue = isOverdue(task);
                    const canShowActions = canManageTasks || canDeleteTask(task);

                    return (
                      <article
                        key={task.id}
                        className={task.completed ? 'task-card-item completed' : 'task-card-item'}
                      >
                        <button
                          className={task.completed ? 'task-status-button checked' : 'task-status-button'}
                          type="button"
                          disabled={!canToggleTask(task)}
                          onClick={() => handleToggleCompleted(task)}
                          aria-label={task.completed ? 'Вернуть задачу в работу' : 'Отметить задачу выполненной'}
                        >
                          {task.completed && <Icon name="check" size={13} weight="bold" />}
                        </button>

                        <div className="task-card-main">
                          <div className="task-card-title-row">
                            <h3>
                              {canManageTasks ? (
                                <button
                                  className="task-title-action"
                                  type="button"
                                  onClick={() => handleEdit(task)}
                                >
                                  {task.title}
                                </button>
                              ) : task.title}
                            </h3>

                            {canShowActions && (
                              <details className="task-more-menu">
                                <summary aria-label={`Действия: ${task.title}`}>
                                  <Icon name="dots" size={19} />
                                </summary>
                                <div className="task-more-menu-content">
                                  {canManageTasks && (
                                    <button
                                      type="button"
                                      onClick={(event) => {
                                        event.currentTarget.closest('details')?.removeAttribute('open');
                                        handleEdit(task);
                                      }}
                                    >
                                      Изменить
                                    </button>
                                  )}
                                  {canDeleteTask(task) && (
                                    <button
                                      className="danger"
                                      type="button"
                                      onClick={(event) => {
                                        event.currentTarget.closest('details')?.removeAttribute('open');
                                        handleDelete(task);
                                      }}
                                    >
                                      Удалить
                                    </button>
                                  )}
                                </div>
                              </details>
                            )}
                          </div>

                          {task.description && (
                            <p className="task-description">{task.description}</p>
                          )}

                          {(task.category_id || task.due_date || task.assignee_id) && (
                            <div className="task-metadata">
                              {task.category_id && (
                                <span>
                                  {categoryMap.get(task.category_id) || 'Категория'}
                                </span>
                              )}
                              {task.due_date && (
                                <span className={overdue ? 'overdue' : ''}>
                                  {overdue ? 'Просрочено · ' : ''}
                                  {formatDate(task.due_date)}
                                </span>
                              )}
                              {task.assignee_id && canManageTasks && (
                                <span>
                                  {memberMap.get(task.assignee_id) || 'Участник'}
                                </span>
                              )}
                            </div>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              </section>
            ))}
          </div>
        )}
      </section>

        {!loading && hasMore && (
          <div className="load-more-wrapper">
            <button
              className="action-button secondary"
              type="button"
              disabled={loadingMore}
              onClick={handleLoadMore}
            >
              {loadingMore ? 'Загрузка...' : 'Показать ещё'}
            </button>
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


export default TasksPage;
