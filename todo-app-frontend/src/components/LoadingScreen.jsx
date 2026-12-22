import React from 'react';

function LoadingScreen({ error = null, onRetry = null }) {
  if (error) {
    return (
      <main className="loading-screen">
        <section className="loading-error-panel" role="alert">
          <span className="loading-error-mark">!</span>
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
    <main
      className="loading-screen loading-skeleton-screen"
      aria-busy="true"
      aria-label="Загружаем рабочее пространство"
    >
      <span className="sr-only" role="status">
        Загружаем рабочее пространство
      </span>

      <aside className="loading-skeleton-sidebar" aria-hidden="true">
        <span className="skeleton-mark" />
        <div className="skeleton-navigation">
          <span className="skeleton-line selected" />
          <span className="skeleton-line" />
          <span className="skeleton-line short" />
          <span className="skeleton-line" />
        </div>
      </aside>

      <section className="loading-skeleton-main" aria-hidden="true">
        <header className="loading-skeleton-topbar">
          <span className="skeleton-topbar-title" />
          <span className="skeleton-avatar" />
        </header>

        <div className="loading-skeleton-content">
          <span className="skeleton-page-title" />
          <div className="skeleton-task-list">
            {[0, 1, 2, 3].map((row) => (
              <div className="skeleton-task-row" key={row}>
                <span className="skeleton-task-check" />
                <span className="skeleton-task-copy">
                  <span />
                  <span className="subline" />
                </span>
                <span className="skeleton-task-date" />
              </div>
            ))}
          </div>
        </div>
      </section>

      <nav className="loading-skeleton-mobile-nav" aria-hidden="true">
        <span />
        <span />
        <span />
        <span />
      </nav>
    </main>
  );
}

export default LoadingScreen;
