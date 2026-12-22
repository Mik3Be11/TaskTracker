import React, { useState } from 'react';

import { api } from '../api/client';
import { useApp } from '../context/AppContext';

import './AcceptInvitationPage.css';


function getErrorText(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  return 'Не удалось принять приглашение';
}


function AcceptInvitationPage({ token, onAccepted }) {
  const {
    refreshWorkspaces,
  } = useApp();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');


  const handleAccept = async () => {
    if (!token || loading) {
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await api.post('/invitations/accept', {
        token,
      });

      await refreshWorkspaces(response.data.id);

      onAccepted();
    } catch (requestError) {
      setError(getErrorText(requestError));
    } finally {
      setLoading(false);
    }
  };


  return (
    <main className="invitation-screen">
      <section className="invitation-card">
        <div className="invitation-brand">
          <div className="brand-mark">T</div>
          <span>TaskTracker</span>
        </div>

        <div className="invitation-content">
          <div className="invitation-icon">✉</div>

          <p className="eyebrow">TEAM INVITATION</p>

          <h1>Вас пригласили<br />в команду</h1>

          <p>
            После принятия приглашения рабочее пространство
            появится в списке ваших пространств.
          </p>

          {!token ? (
            <div className="error-message" role="alert">
              Ссылка приглашения не содержит токен.
            </div>
          ) : (
            <button
              className="invitation-accept-button"
              type="button"
              disabled={loading}
              onClick={handleAccept}
            >
              {loading ? 'Принимаем приглашение...' : 'Принять приглашение'}
            </button>
          )}

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}
        </div>

        <p className="invitation-footer">
          TaskTracker · Совместная работа над задачами
        </p>
      </section>
    </main>
  );
}


export default AcceptInvitationPage;