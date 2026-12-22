import React from 'react';

import { API_BASE_URL } from '../api/client';
import Icon from './Icon';


function LoginPage({ error, onRetry, invitationPending }) {
  const handleTelegramLogin = () => {
    window.location.assign(API_BASE_URL + '/auth/telegram/login');
  };

  return (
    <main className="login-screen">
      <section className="login-aside" aria-label="О TaskTracker">
        <a className="login-brand" href="/" aria-label="TaskTracker — главная">
          <span className="brand-mark" aria-hidden="true">
            <span />
            <span />
          </span>
          <span className="brand-name">TaskTracker</span>
        </a>

        <div className="login-hero">
          <h1>Задачи и команда — в одном рабочем пространстве.</h1>
          <p>
            Планируйте личные дела, распределяйте работу и держите общий
            результат в поле зрения.
          </p>
        </div>

        <div className="login-aside-footer">
          <span>Личные и командные задачи</span>
        </div>
      </section>

      <section className="login-main" aria-labelledby="login-title">
        <div className="login-card">
          <div className="login-card-mark">
            <Icon name="user" size={22} />
          </div>

          <p className="login-eyebrow">
            {invitationPending ? 'Приглашение в команду' : 'Вход в приложение'}
          </p>
          <h2 id="login-title">
            {invitationPending ? 'Примите приглашение' : 'Войдите в TaskTracker'}
          </h2>
          <p className="login-description">
            {invitationPending
              ? 'Подтвердите аккаунт через Telegram, чтобы присоединиться к рабочему пространству.'
              : 'Используйте Telegram для безопасного входа. Пароль для TaskTracker не нужен.'}
          </p>

          <button
            className="telegram-login-button"
            onClick={handleTelegramLogin}
            type="button"
          >
            <Icon name="telegram" size={20} />
            <span>Продолжить через Telegram</span>
            <Icon name="arrowUpRight" size={17} />
          </button>

          <p className="login-security-note">
            После нажатия откроется страница подтверждения Telegram.
          </p>

          {error && (
            <div className="error-message" role="alert">
              <p>{error}</p>
              <button onClick={onRetry} type="button">
                Повторить загрузку
              </button>
            </div>
          )}
        </div>
      </section>
    </main>
  );
}

export default LoginPage;
