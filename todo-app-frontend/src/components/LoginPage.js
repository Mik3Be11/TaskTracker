import React from 'react';

import { API_BASE_URL } from '../api/client';


function LoginPage({ error, onRetry, invitationPending }) {
  const handleTelegramLogin = () => {
    window.location.assign(
      `${API_BASE_URL}/auth/telegram/login`
    );
  };

  return (
    <main className="login-screen">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-mark">T</div>
          <span>TaskTracker</span>
        </div>

        <div className="login-content">
          <p className="eyebrow">PERSONAL WORKSPACE</p>

          <h1>Все задачи<br />в одном месте</h1>

          <p className="login-description">
              {invitationPending
                  ? 'Войдите через Telegram, чтобы принять приглашение и присоединиться к команде.'
                  : 'Организуйте задачи, управляйте проектами и работайте вместе с командой.'}
          </p>

          <button
            className="telegram-login-button"
            onClick={handleTelegramLogin}
            type="button"
          >
            <span>Войти через Telegram</span>
            <span aria-hidden="true">→</span>
          </button>

          {error && (
            <div className="error-message" role="alert">
              <p>{error}</p>

              <button onClick={onRetry} type="button">
                Повторить загрузку
              </button>
            </div>
          )}
        </div>

        <p className="login-footer">
          TaskTracker · Пространство для ваших задач
        </p>
      </section>
    </main>
  );
}

export default LoginPage;