import React, { useEffect, useState } from 'react';

import { useApp } from './context/AppContext';

import LoadingScreen from './components/LoadingScreen';
import LoginPage from './components/LoginPage';
import AppShell from './components/AppShell';
import AcceptInvitationPage from './components/AcceptInvitationPage';

import './App.css';
import './design-system.css';


const PENDING_INVITATION_KEY = 'tasktracker_pending_invitation';


function App() {
  const {
    user,
    loading,
    error,
    loadApp,
  } = useApp();


  const [pendingInvitationToken, setPendingInvitationToken] = useState(
    () => sessionStorage.getItem(PENDING_INVITATION_KEY)
  );

  const [isInvitationRoute, setIsInvitationRoute] = useState(
    () => window.location.pathname === '/invitations/accept'
  );


  useEffect(() => {
    const currentUrl = new URL(window.location.href);

    if (currentUrl.pathname !== '/invitations/accept') {
      return;
    }

    const fragmentToken = new URLSearchParams(
      currentUrl.hash.slice(1)
    ).get('token');

    // Keep accepting older query-string links while new invites use fragments,
    // which are not sent to the server in HTTP requests.
    const token = fragmentToken || currentUrl.searchParams.get('token');

    if (token) {
      sessionStorage.setItem(PENDING_INVITATION_KEY, token);
      setPendingInvitationToken(token);
    }

    window.history.replaceState(
      {},
      document.title,
      currentUrl.pathname
    );
  }, []);


  const handleInvitationAccepted = () => {
    sessionStorage.removeItem(PENDING_INVITATION_KEY);

    setPendingInvitationToken(null);
    setIsInvitationRoute(false);

    window.history.replaceState(
      {},
      document.title,
      '/'
    );
  };


  if (user && error) {
    return (
      <LoadingScreen
        error={error}
        onRetry={loadApp}
      />
    );
  }

  if (loading && user) {
    return <LoadingScreen />;
  }

  if (!user) {
    return (
      <LoginPage
        error={error}
        onRetry={loadApp}
        invitationPending={Boolean(pendingInvitationToken)}
        isBootstrapping={loading && !error}
      />
    );
  }


  if (pendingInvitationToken || isInvitationRoute) {
    return (
      <AcceptInvitationPage
        token={pendingInvitationToken}
        onAccepted={handleInvitationAccepted}
      />
    );
  }


  return <AppShell />;
}


export default App;
