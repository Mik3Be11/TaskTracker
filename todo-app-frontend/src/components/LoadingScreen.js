import React from 'react';

function LoadingScreen() {
  return (
    <main className="loading-screen">
      <div className="loading-brand">
        <span className="brand-mark" aria-hidden="true">
          <span />
          <span />
        </span>
        <span className="brand-name">tasktracker</span>
      </div>
      <div className="loading-progress">
        <span />
      </div>
      <p>Подготавливаем ваше пространство</p>
    </main>
  );
}

export default LoadingScreen;
