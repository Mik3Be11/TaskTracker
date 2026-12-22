import React from 'react';

import { API_BASE_URL } from '../api/client';
import Icon from './Icon';


function LoginPage({ error, onRetry, invitationPending }) {
  const handleTelegramLogin = () => {
    window.location.assign(`${API_BASE_URL}/auth/telegram/login`);
  };

  return (
    <main className="login-screen">
      <section className="login-aside">
        <div className="login-brand">
          <span className="brand-mark" aria-hidden="true">
            <span />
            <span />
          </span>
          <span className="brand-name">tasktracker</span>
        </div>

        <div className="login-hero">
          <p className="login-overline">WORK, IN GOOD ORDER</p>
          <h1>Видно, кто делает.<br /><em>Понятно, что дальше.</em></h1>
          <p>
            Задачи, люди и проекты — в одном спокойном рабочем пространстве.
            Всё важное видно. Следующий шаг понятен.
          </p>
        </div>

        <div className="login-aside-footer">
          <span>PERSONAL WORKSPACE</span>
          <span>01 — 04</span>
        </div>

        <div className="login-graphic" aria-hidden="true">
          <div className="graphic-ring ring-one" />
          <div className="graphic-ring ring-two" />
          <div className="graphic-slab">
            <span className="graphic-slab-kicker">TODAY</span>
            <span className="graphic-slab-title">Make room<br />for focus.</span>
            <span className="graphic-slab-line" />
            <span className="graphic-slab-foot">TASK · PEOPLE · TIME</span>
          </div>
          <span className="graphic-coordinate">52° 31' 12.0&quot; N</span>
        </div>
      </section>

      <section className="login-main">
        <div className="login-main-top">
          <span>{invitationPending ? 'ПРИГЛАШЕНИЕ В КОМАНДУ' : 'РАБОЧЕЕ ПРОСТРАНСТВО'}</span>
          <span>ВХОД ПО TELEGRAM</span>
        </div>

        <div className="login-card">
          <div className="login-card-mark">
            <Icon name="user" size={21} />
          </div>

          <p className="login-eyebrow">
            {invitationPending ? 'ВАС ЖДУТ В КОМАНДЕ' : 'С ВОЗВРАЩЕНИЕМ'}
          </p>
          <h2>
            {invitationPending ? 'Примите приглашение.' : 'Начните с простого.'}
          </h2>
          <p className="login-description">
            {invitationPending
              ? 'Войдите через Telegram, чтобы подтвердить аккаунт и присоединиться к рабочему пространству.'
              : 'Войдите через Telegram. Ваше личное пространство уже будет ждать вас.'}
          </p>

          <button
            className="telegram-login-button"
            onClick={handleTelegramLogin}
            type="button"
          >
            <Icon name="telegram" size={19} />
            <span>Продолжить через Telegram</span>
            <Icon name="arrowUpRight" size={17} />
          </button>

          <div className="login-security-note">
            <span className="security-indicator" />
            <span>Защищённый вход · Без пароля</span>
          </div>

          {error && (
            <div className="error-message" role="alert">
              <p>{error}</p>
              <button onClick={onRetry} type="button">Повторить загрузку</button>
            </div>
          )}
        </div>

        <footer className="login-main-footer">
          <span>TaskTracker</span>
          <span>ЛИЧНОЕ И КОМАНДНОЕ ПРОСТРАНСТВО</span>
        </footer>
      </section>
    </main>
  );
}

export default LoginPage;
