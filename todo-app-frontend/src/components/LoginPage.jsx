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
            {invitationPending ? 'Приглашение ж��q�^