import React, {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';

import './TeamPage.css';
import ConfirmationDialog from './ConfirmationDialog';


const ROLE_LABELS = {
  owner: 'Владелец',
  manager: 'Менеджер',
  member: 'Участник',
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
  return new Date(value).toLocaleDateString('ru-RU');
}


function TeamPage() {
  const {
    user,
    workspaces,
    currentWorkspace,
    currentWorkspaceId,
    switchWorkspace,
    refreshWorkspaces,
  } = useApp();


  const role = currentWorkspace?.role;
  const isGroup = currentWorkspace?.kind === 'group';

  const isOwner = role === 'owner';
  const canManageTeam = isOwner || role === 'manager';


  const [members, setMembers] = useState([]);
  const [invitations, setInvitations] = useState([]);

  const [groupName, setGroupName] = useState('');
  const [invitationRole, setInvitationRole] = useState('member');

  const [createdInviteLink, setCreatedInviteLink] = useState('');

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [confirmation, setConfirmation] = useState(null);
  const loadRequestId = useRef(0);


  const loadTeam = useCallback(async () => {
    const requestId = ++loadRequestId.current;

    if (!isGroup || !currentWorkspaceId) {
      setMembers([]);
      setInvitations([]);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError('');

    try {
      const membersResponse = await api.get('/workspaces/members');

      if (requestId !== loadRequestId.current) {
        return;
      }

      setMembers(
        Array.isArray(membersResponse.data)
          ? membersResponse.data
          : []
      );

      if (canManageTeam) {
        const invitationsResponse = await api.get('/invitations');

        if (requestId !== loadRequestId.current) {
          return;
        }

        setInvitations(
          Array.isArray(invitationsResponse.data)
            ? invitationsResponse.data
            : []
        );
      } else {
        setInvitations([]);
      }
    } catch (requestError) {
      if (requestId === loadRequestId.current) {
        setError(getErrorText(requestError));
      }
    } finally {
      if (requestId === loadRequestId.current) {
        setLoading(false);
      }
    }
  }, [isGroup, currentWorkspaceId, canManageTeam]);


  useEffect(() => {
    setMembers([]);
    setInvitations([]);
    setCreatedInviteLink('');
    setMessage('');
    setError('');

    loadTeam();
  }, [loadTeam]);


  useEffect(() => {
    if (!isOwner && invitationRole === 'manager') {
      setInvitationRole('member');
    }
  }, [isOwner, invitationRole]);


  const groupWorkspaces = workspaces.filter(
    (workspace) => workspace.kind === 'group'
  );


  const handleCreateGroup = async (event) => {
    event.preventDefault();

    const name = groupName.trim();

    if (!name) {
      return;
    }

    setSaving(true);
    setError('');
    setMessage('');

    try {
      const response = await api.post('/workspaces', { name });

      await refreshWorkspaces(response.data.id);

      setGroupName('');
      setMessage(`Создано пространство «${response.data.name}»`);
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSaving(false);
    }
  };


  const handleCreateInvitation = async (event) => {
    event.preventDefault();

    setSaving(true);
    setError('');
    setMessage('');
    setCreatedInviteLink('');

    try {
      const response = await api.post('/invitations', {
        role: invitationRole,
      });

      const inviteUrl = new URL(
        '/invitations/accept',
        window.location.origin
      );
      inviteUrl.hash = new URLSearchParams({
        token: response.data.token,
      }).toString();

      setCreatedInviteLink(inviteUrl.toString());
      setMessage('Приглашение создано');

      await loadTeam();
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setSaving(false);
    }
  };


  const handleCopyInvitation = async () => {
    try {
      await navigator.clipboard.writeText(createdInviteLink);
      setMessage('Ссылка скопирована');
    } catch (requestError) {
      setError('Не удалось скопировать ссылку. Выделите её и скопируйте вручную.');
    }
  };


  const handleRevokeInvitation = (invitation) => {
    setConfirmation({
      eyebrow: 'Управление доступом',
      title: 'Отозвать приглашение?',
      description: 'Ссылка перестанет работать. Если человек ещё не присоединился, ему потребуется новое приглашение.',
      confirmLabel: 'Отозвать ссылку',
      danger: true,
      onConfirm: async () => {
        setError('');
        setMessage('');

        try {
          await api.delete(`/invitations/${invitation.id}`);
          setMessage('Приглашение отозвано');
          await loadTeam();
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  const handleUpdateRole = async (member, newRole) => {
    if (newRole === member.role) {
      return;
    }

    setError('');
    setMessage('');

    try {
      await api.patch(
        `/workspaces/members/${member.user_id}`,
        { role: newRole }
      );

      setMessage(`Роль пользователя ${member.display_name} изменена`);

      await loadTeam();
      await refreshWorkspaces();
    } catch (requestError) {
      setError(getErrorText(requestError));
    }
  };


  const handleRemoveMember = (member) => {
    setConfirmation({
      eyebrow: 'Состав команды',
      title: 'Удалить участника?',
      description: `${member.display_name} потеряет доступ к этому пространству. Его задачи останутся в команде, но будут сняты с назначения.`,
      confirmLabel: 'Удалить участника',
      danger: true,
      onConfirm: async () => {
        setError('');
        setMessage('');

        try {
          await api.delete(`/workspaces/members/${member.user_id}`);
          setMessage(`${member.display_name} удалён из команды`);
          await loadTeam();
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  const handleTransferOwnership = (member) => {
    setConfirmation({
      eyebrow: 'Права владельца',
      title: 'Передать владение пространством?',
      description: `${member.display_name} станет владельцем. Ваша роль изменится на менеджера; вы сохраните доступ к задачам и команде.`,
      confirmLabel: 'Передать владение',
      onConfirm: async () => {
        setError('');
        setMessage('');

        try {
          await api.post('/workspaces/transfer-ownership', {
            target_user_id: member.user_id,
          });

          await refreshWorkspaces();
          setMessage(`Владение передано пользователю ${member.display_name}`);
          await loadTeam();
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  const handleLeaveWorkspace = () => {
    setConfirmation({
      eyebrow: 'Рабочее пространство',
      title: 'Покинуть команду?',
      description: 'Вы потеряете доступ к задачам и участникам этого пространства. Ваши назначенные задачи останутся в команде без исполнителя.',
      confirmLabel: 'Покинуть пространство',
      danger: true,
      onConfirm: async () => {
        setError('');

        try {
          await api.post('/workspaces/leave');
          await refreshWorkspaces();
          setMessage('Вы вышли из рабочего пространства');
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  const handleDeleteWorkspace = () => {
    const workspaceName = currentWorkspace?.name || 'это пространство';

    setConfirmation({
      eyebrow: 'Необратимое действие',
      title: 'Удалить рабочее пространство?',
      description: `«${workspaceName}» и все связанные задачи, категории, приглашения и участники будут удалены. Восстановить данные будет невозможно.`,
      confirmLabel: 'Удалить пространство',
      danger: true,
      onConfirm: async () => {
        setError('');

        try {
          await api.delete('/workspaces/current');
          await refreshWorkspaces();
          setMessage('Рабочее пространство удалено');
        } catch (requestError) {
          setError(getErrorText(requestError));
        }
      },
    });
  };


  return (
    <div className="team-page">
      <section className="team-overview">
        <div>
          <p className="eyebrow">Рабочее пространство</p>
          <h1>Команда</h1>
          <p className="page-description">
            Управляйте пространствами, участниками и приглашениями.
          </p>
        </div>

        <div className="team-stat">
          <span>Мои группы</span>
          <strong>{groupWorkspaces.length}</strong>
        </div>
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


      <section className="team-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Ваши пространства</p>
            <h2>Рабочие пространства</h2>
          </div>
        </div>

        <div className="workspace-list">
          {workspaces.map((workspace) => (
            <button
              key={workspace.id}
              type="button"
              className={
                workspace.id === currentWorkspaceId
                  ? 'workspace-card selected'
                  : 'workspace-card'
              }
              onClick={() => switchWorkspace(workspace.id)}
            >
              <span className="workspace-card-icon">
                {workspace.kind === 'personal' ? '◉' : '◎'}
              </span>

              <span className="workspace-card-info">
                <strong>{workspace.name}</strong>
                <small>
                  {workspace.kind === 'personal'
                    ? 'Личное пространство'
                    : ROLE_LABELS[workspace.role]}
                </small>
              </span>

              {workspace.id === currentWorkspaceId && (
                <span className="workspace-selected-mark">✓</span>
              )}
            </button>
          ))}
        </div>
      </section>


      <section className="team-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Новое пространство</p>
            <h2>Новая команда</h2>
          </div>
        </div>

        <form className="group-create-form" onSubmit={handleCreateGroup}>
          <label className="field-group">
            <span>Название пространства</span>

            <input
              type="text"
              value={groupName}
              onChange={(event) => setGroupName(event.target.value)}
              placeholder="Например, Команда разработки"
              maxLength={120}
              required
            />
          </label>

          <button
            className="action-button primary"
            type="submit"
            disabled={saving || !groupName.trim()}
          >
            {saving ? 'Создание...' : 'Создать пространство'}
          </button>
        </form>
      </section>


      {!isGroup ? (
        <section className="team-section team-empty">
          <h2>Вы находитесь в личном пространстве</h2>
          <p>
            Выберите одну из своих групп выше или создайте новую,
            чтобы приглашать участников и работать вместе.
          </p>
        </section>
      ) : (
        <>
          <section className="team-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Участники</p>
                <h2>Участники команды</h2>
              </div>

              <span className="team-count">
                {members.length} участников
              </span>
            </div>


            {loading ? (
              <div className="team-empty">Загружаем участников...</div>
            ) : members.length === 0 ? (
              <div className="team-empty">
                В этом пространстве пока нет участников.
              </div>
            ) : (
              <div className="member-list">
                {members.map((member) => {
                  const isCurrentUser = member.user_id === user?.id;
                  const isMemberOwner = member.role === 'owner';

                  return (
                    <article
                      key={member.user_id}
                      className="member-card"
                    >
                      <div className="member-avatar">
                        {member.avatar_url ? (
                          <img
                            src={member.avatar_url}
                            alt=""
                            referrerPolicy="no-referrer"
                          />
                        ) : (
                          (member.display_name?.[0] || 'U').toUpperCase()
                        )}
                      </div>

                      <div className="member-info">
                        <strong>
                          {member.display_name}
                          {isCurrentUser && ' (вы)'}
                        </strong>

                        <span>
                          {member.telegram_username
                            ? `@${member.telegram_username}`
                            : 'Пользователь Telegram'}
                        </span>

                        <small>
                          В команде с {formatDate(member.joined_at)}
                        </small>
                      </div>

                      <span className={`member-role ${member.role}`}>
                        {ROLE_LABELS[member.role]}
                      </span>


                      {isOwner && !isCurrentUser && !isMemberOwner && (
                        <div className="member-actions">
                          <select
                            value={member.role}
                            aria-label={`Роль ${member.display_name}`}
                            onChange={(event) => {
                              handleUpdateRole(
                                member,
                                event.target.value
                              );
                            }}
                          >
                            <option value="member">Участник</option>
                            <option value="manager">Менеджер</option>
                          </select>

                          <button
                            className="text-button"
                            type="button"
                            onClick={() => handleTransferOwnership(member)}
                          >
                            Передать владение
                          </button>

                          <button
                            className="text-button danger"
                            type="button"
                            onClick={() => handleRemoveMember(member)}
                          >
                            Удалить
                          </button>
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            )}
          </section>


          {canManageTeam && (
            <>
              <section className="team-section">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">Приглашения</p>
                    <h2>Пригласить участника</h2>
                  </div>
                </div>

                <form
                  className="invitation-create-form"
                  onSubmit={handleCreateInvitation}
                >
                  <label className="field-group">
                    <span>Роль приглашённого</span>

                    <select
                      value={invitationRole}
                      onChange={(event) => {
                        setInvitationRole(event.target.value);
                      }}
                    >
                      {isOwner && (
                        <option value="manager">Менеджер</option>
                      )}

                      <option value="member">Участник</option>
                    </select>
                  </label>

                  <button
                    className="action-button primary"
                    type="submit"
                    disabled={saving}
                  >
                    {saving ? 'Создание...' : 'Создать приглашение'}
                  </button>
                </form>


                {createdInviteLink && (
                  <div className="created-invitation">
                    <strong>Ссылка готова</strong>

                    <p>
                      Передайте эту ссылку человеку, которого хотите
                      пригласить. Она действует 7 дней и используется один раз.
                    </p>

                    <div className="invite-link-row">
                      <input
                        type="text"
                        value={createdInviteLink}
                        readOnly
                        onFocus={(event) => event.target.select()}
                      />

                      <button
                        className="action-button primary"
                        type="button"
                        onClick={handleCopyInvitation}
                      >
                        Копировать
                      </button>
                    </div>

                    <small>
                      Секретный токен не хранится в списке приглашений.
                      Сохраните ссылку сейчас.
                    </small>
                  </div>
                )}
              </section>


              <section className="team-section">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">Ожидают ответа</p>
                    <h2>Активные приглашения</h2>
                  </div>
                </div>

                {invitations.length === 0 ? (
                  <div className="team-empty">
                    Активных приглашений нет.
                  </div>
                ) : (
                  <div className="invitation-list">
                    {invitations.map((invitation) => (
                      <article
                        className="invitation-card"
                        key={invitation.id}
                      >
                        <div>
                          <strong>
                            {ROLE_LABELS[invitation.role]}
                          </strong>

                          <span>
                            Создано: {formatDate(invitation.created_at)}
                          </span>

                          <small>
                            Действует до: {formatDate(invitation.expires_at)}
                          </small>
                        </div>

                        {(isOwner || invitation.invited_by_id === user?.id) && (
                          <button
                            className="text-button danger"
                            type="button"
                            onClick={() => {
                              handleRevokeInvitation(invitation);
                            }}
                          >
                            Отозвать
                          </button>
                        )}
                      </article>
                    ))}
                  </div>
                )}
              </section>
            </>
          )}


          <section className="team-section workspace-danger-zone">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Рабочее пространство SETTINGS</p>
                <h2>Управление пространством</h2>
              </div>
            </div>

            {isOwner ? (
              <>
                <p>
                  Владение можно передать другому участнику.
                  После передачи вы станете менеджером.
                </p>

                <button
                  className="action-button danger-button"
                  type="button"
                  onClick={handleDeleteWorkspace}
                >
                  Удалить рабочее пространство
                </button>
              </>
            ) : (
              <>
                <p>
                  Вы можете покинуть это пространство. Ваши назначенные
                  задачи останутся в команде без исполнителя.
                </p>

                <button
                  className="action-button danger-button"
                  type="button"
                  onClick={handleLeaveWorkspace}
                >
                  Покинуть пространство
                </button>
              </>
            )}
          </section>
        </>
      )}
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


export default TeamPage;