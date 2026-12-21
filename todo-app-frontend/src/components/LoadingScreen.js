import React from 'react';

function LoadingScreen() {
  return (
    <main className="loading-screen">
      <div className="loading-spinner" />
      <p>Загружаем TaskTracker...</p>
    </main>
  );
}

export default LoadingScreen;