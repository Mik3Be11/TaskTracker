import React, { useCallback, useEffect, useRef, useState } from 'react';

import { API_BASE_URL } from '../api/client';
import Icon from './Icon';

const SWIPE_THRESHOLD = 0.84;
const SUCCESS_DELAY_MS = 520;
const NAVIGATION_DELAY_MS = 920;
const CLICK_SUPPRESSION_MS = 280;

function LoginPage({ error, onRetry, invitationPending }) {
  const linkRef = useRef(null);
  const trackRef = useRef(null);
  const thumbRef = useRef(null);
  const pointerIdRef = useRef(null);
  const startXRef = useRef(0);
  const startProgressRef = useRef(0);
  const progressRef = useRef(0);
  const movedRef = useRef(false);
  const phaseRef = useRef('idle');
  const allowNavigationRef = useRef(false);
  const suppressClickRef = useRef(false);
  const suppressClickTimerRef = useRef(null);
  const successTimerRef = useRef(null);
  const navigationTimerRef = useRef(null);

  const [phase, setPhase] = useState('idle');

  const getTravelDistance = useCallback(() => {
    const track = trackRef.current;
    const thumb = thumbRef.current;

    if (!track || !thumb) {
      return 0;
    }

    return Math.max(0, track.clientWidth - thumb.offsetWidth - 10);
  }, []);

  const paintProgress = useCallback((value) => {
    const progress = Math.max(0, Math.min(1, value));
    const track = trackRef.current;

    progressRef.current = progress;

    if (!track) {
      return;
    }

    track.style.setProperty('--swipe-progress', progress.toFixed(3));
    track.style.setProperty('--swipe-fill', `${(progress * 100).toFixed(2)}%`);
    track.style.setProperty('--swipe-x', `${(progress * getTravelDistance()).toFixed(1)}px`);
  }, [getTravelDistance]);

  const resetSlider = useCallback(() => {
    if (phaseRef.current !== 'idle') {
      phaseRef.current = 'idle';
      setPhase('idle');
    }

    trackRef.current?.classList.remove('is-dragging');
    paintProgress(0);
  }, [paintProgress]);

  const beginLogin = useCallback(() => {
    if (phaseRef.current !== 'idle') {
      return;
    }

    phaseRef.current = 'success';
    setPhase('success');
    trackRef.current?.classList.remove('is-dragging');
    paintProgress(1);

    successTimerRef.current = window.setTimeout(() => {
      phaseRef.current = 'redirecting';
      setPhase('redirecting');
    }, SUCCESS_DELAY_MS);

    navigationTimerRef.current = window.setTimeout(() => {
      allowNavigationRef.current = true;
      linkRef.current?.click();
    }, NAVIGATION_DELAY_MS);
  }, [paintProgress]);

  const handleClick = (event) => {
    if (allowNavigationRef.current) {
      allowNavigationRef.current = false;
      return;
    }

    event.preventDefault();

    if (suppressClickRef.current) {
      suppressClickRef.current = false;
      window.clearTimeout(suppressClickTimerRef.current);
      return;
    }

    beginLogin();
  };

  const handlePointerDown = (event) => {
    if (phaseRef.current !== 'idle' || !event.isPrimary) {
      return;
    }

    event.preventDefault();

    pointerIdRef.current = event.pointerId;
    startXRef.current = event.clientX;
    startProgressRef.current = progressRef.current;
    movedRef.current = false;

    trackRef.current?.classList.add('is-dragging');
    event.currentTarget.setPointerCapture(event.pointerId);
  };

  const handlePointerMove = (event) => {
    if (
      pointerIdRef.current !== event.pointerId ||
      phaseRef.current !== 'idle'
    ) {
      return;
    }

    const delta = event.clientX - startXRef.current;

    if (Math.abs(delta) > 3) {
      movedRef.current = true;
    }

    const travel = getTravelDistance();

    if (travel > 0) {
      paintProgress(startProgressRef.current + delta / travel);
    }
  };

  const handlePointerUp = (event) => {
    if (pointerIdRef.current !== event.pointerId) {
      return;
    }

    pointerIdRef.current = null;
    trackRef.current?.classList.remove('is-dragging');

    if (!movedRef.current) {
      return;
    }

    suppressClickRef.current = true;
    window.clearTimeout(suppressClickTimerRef.current);
    suppressClickTimerRef.current = window.setTimeout(() => {
      suppressClickRef.current = false;
    }, CLICK_SUPPRESSION_MS);

    if (progressRef.current >= SWIPE_THRESHOLD) {
      beginLogin();
    } else {
      paintProgress(0);
    }
  };

  const handlePointerCancel = (event) => {
    if (pointerIdRef.current !== event.pointerId) {
      return;
    }

    pointerIdRef.current = null;
    trackRef.current?.classList.remove('is-dragging');
    paintProgress(0);
  };

  const handleKeyDown = (event) => {
    if (phaseRef.current !== 'idle') {
      if (event.key === 'Escape' || event.key === 'Home') {
        event.preventDefault();
        window.clearTimeout(successTimerRef.current);
        window.clearTimeout(navigationTimerRef.current);
        phaseRef.current = 'idle';
        setPhase('idle');
        paintProgress(0);
      }

      return;
    }

    if (event.key === ' ') {
      event.preventDefault();
      beginLogin();
      return;
    }

    if (event.key === 'ArrowRight' || event.key === 'ArrowUp') {
      event.preventDefault();
      const next = Math.min(1, progressRef.current + 0.12);
      paintProgress(next);

      if (next >= SWIPE_THRESHOLD) {
        beginLogin();
      }

      return;
    }

    if (event.key === 'ArrowLeft' || event.key === 'ArrowDown') {
      event.preventDefault();
      paintProgress(progressRef.current - 0.12);
      return;
    }

    if (event.key === 'End') {
      event.preventDefault();
      beginLogin();
      return;
    }

    if (event.key === 'Home' || event.key === 'Escape') {
      event.preventDefault();
      resetSlider();
    }
  };

  useEffect(() => {
    paintProgress(0);

    return () => {
      window.clearTimeout(successTimerRef.current);
      window.clearTimeout(navigationTimerRef.current);
      window.clearTimeout(suppressClickTimerRef.current);
    };
  }, [paintProgress]);

  const label = phase === 'success'
    ? 'Готово'
    : phase === 'redirecting'
      ? 'Переходим в Telegram…'
      : invitationPending
        ? 'Проведите для принятия приглашения'
        : 'Проведите для входа';

  return (
    <main className="login-screen login-screen-swipe">
      <h1 className="sr-only">Вход через Telegram</h1>
      <div className="telegram-login-content">
        <a
          ref={(element) => {
            linkRef.current = element;
            trackRef.current = element;
          }}
          className={`telegram-swipe${phase !== 'idle' ? ' is-success' : ''}${phase === 'redirecting' ? ' is-redirecting' : ''}`}
          href={`${API_BASE_URL}/auth/telegram/login`}
          target="_top"
          aria-label={label}
          aria-describedby="telegram-swipe-help"
          onClick={handleClick}
          onKeyDown={handleKeyDown}
        >
          <span className="telegram-swipe-label" aria-hidden="true">
            {label}
          </span>

          <span
            ref={thumbRef}
            className="telegram-swipe-thumb"
            aria-hidden="true"
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerCancel={handlePointerCancel}
          >
            <Icon name="telegram" size={27} weight="fill" className="telegram-swipe-icon" />
            <Icon name="check" size={27} weight="bold" className="telegram-swipe-check" />
          </span>
        </a>

        <span id="telegram-swipe-help" className="sr-only">
          Переместите круг слева направо, чтобы войти через Telegram. Также можно нажать Enter или пробел.
        </span>
        <span className="sr-only" role="status" aria-live="polite" aria-atomic="true">
          {phase === 'success'
            ? 'Вход подтверждён.'
            : phase === 'redirecting'
              ? 'Переходим к подтверждению Telegram.'
              : ''}
        </span>

        {error && (
          <div className="telegram-login-error" role="alert">
            <span>{error}</span>
            <button type="button" onClick={onRetry}>
              Повторить
            </button>
          </div>
        )}
      </div>
    </main>
  );
}

export default LoginPage;
