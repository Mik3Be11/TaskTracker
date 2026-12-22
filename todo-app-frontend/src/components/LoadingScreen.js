import React from 'react';

function LoadingScreen({ error = null, onRetry = null }) {
  if (error) {
    return (
      <main className="loading-screen">
        <section className="loading-error-panel" role="alert">
          <span className="loading-error-mark">!</span>
          <p className="eyebrow">TASKTRACKER</p>
          <h1>Не удалось загрузить рабочее пространство</h1>
          <p>{error}</p>
          <button
            className="action-button primary"
            type="button"
            onClick={onRetry}
          >
            Повторить попытку
          </button>
        </section>
      </main>
    );
  }

  return (
    <main className="loading-screen" aria-live="polite">
      <div className="loading-spinner" />
      <p>Загружаем TaskTracker...</p>
    </main>
  );
}

export default LoadingScreen;
