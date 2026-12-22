import React, { useCallback, useEffect, useRef, useState } from 'react';

import { API_BASE_URL } from '../api/client';
import Icon from './Icon';

const SWIPE_THRESHOLD = 0.84;
const CLICK_SUPPRESSION_MS = 280;
const DOT_WAVE_DURATION = 3000;

// One 3-second cycle contains four beats: 1 -> 2 -> 3 -> 2.
// Dot 1 is shared by the end and start of adjacent iterations, so the
// wave loops without repeating the first beat at the boundary.
const DOT_WAVE_FRAMES = [
  [
    { offset: 0, transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)' },
    { offset: .08, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: .92, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: 1, transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)', easing: 'cubic-bezier(.4,0,.2,1)' },
  ],
  [
    { offset: 0, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: .17, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: .25, transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: .33, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: .67, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: .75, transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: .83, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: 1, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
  ],
  [
    { offset: 0, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: .42, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
    { offset: .5, transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: .58, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)', easing: 'cubic-bezier(.4,0,.2,1)' },
    { offset: 1, transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
  ],
];

function LoginPage({
  error,
  onRetry,
  invitationPending,
  isBootstrapping = false,
}) {
  const stageRef = useRef(null);
  const dotsRef = useRef(null);
  const orbRef = useRef(null);
  const loginContentRef = useRef(null);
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
  const navigationFrameRef = useRef(null);
  const returnTimerRef = useRef(null);
  const clearTimerRef = useRef(null);
  const sequenceRef = useRef(0);
  const animationsRef = useRef([]);
  const startupTimeoutsRef = useRef([]);
  const waveStartedAtRef = useRef(null);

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
    const thumb = thumbRef.current;

    progressRef.current = progress;

    if (!track || !thumb) {
      return;
    }

    const travel = getTravelDistance();
    const radius = thumb.offsetWidth / 2;
    const base = radius + travel;
    const visible = base > 0
      ? ((radius + progress * travel) / base) * 100
      : 100;
    const returning = track.classList.contains('is-returning');

    track.style.setProperty('--swipe-progress', progress.toFixed(3));
    track.style.setProperty('--swipe-x', (progress * travel).toFixed(1) + 'px');
    track.style.setProperty('--swipe-fill-base', base + 'px');
    track.style.setProperty('--swipe-fill-visible', visible.toFixed(3) + '%');
    track.style.setProperty(
      '--swipe-fill-opacity',
      progress > 0 || returning ? '1' : '0',
    );
  }, [getTravelDistance]);

  const resetSlider = useCallback(() => {
    if (phaseRef.current !== 'idle') {
      phaseRef.current = 'idle';
      setPhase('idle');
    }

    window.clearTimeout(returnTimerRef.current);
    window.clearTimeout(clearTimerRef.current);

    const track = trackRef.current;
    if (!track) {
      return;
    }

    track.classList.remove('is-dragging', 'is-clearing');

    if (progressRef.current <= 0.003) {
      track.classList.remove('is-returning');
      paintProgress(0);
      return;
    }

    track.classList.add('is-returning');
    paintProgress(0);

    returnTimerRef.current = window.setTimeout(() => {
      track.classList.remove('is-returning');
      track.classList.add('is-clearing');
      paintProgress(0);

      clearTimerRef.current = window.setTimeout(() => {
        track.classList.remove('is-clearing');
        paintProgress(0);
      }, 180);
    }, 320);
  }, [paintProgress]);

  const beginLogin = useCallback(() => {
    if (phaseRef.current !== 'idle') {
      return;
    }

    phaseRef.current = 'success';
    setPhase('success');
    trackRef.current?.classList.remove('is-dragging', 'is-returning', 'is-clearing');
    paintProgress(1);

    // Keep the existing server-side OIDC flow; animation never delays navigation.
    navigationFrameRef.current = window.requestAnimationFrame(() => {
      navigationFrameRef.current = null;

      if (phaseRef.current !== 'success') {
        return;
      }

      allowNavigationRef.current = true;
      linkRef.current?.click();
    });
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

    trackRef.current?.classList.remove('is-returning', 'is-clearing');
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
      resetSlider();
    }
  };

  const handlePointerCancel = (event) => {
    if (pointerIdRef.current !== event.pointerId) {
      return;
    }

    pointerIdRef.current = null;
    resetSlider();
  };

  const handleKeyDown = (event) => {
    if (phaseRef.current !== 'idle') {
      if (event.key === 'Escape' || event.key === 'Home') {
        event.preventDefault();

        if (navigationFrameRef.current !== null) {
          window.cancelAnimationFrame(navigationFrameRef.current);
          navigationFrameRef.current = null;
        }

        allowNavigationRef.current = false;
        phaseRef.current = 'idle';
        setPhase('idle');
        resetSlider();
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

    if (event.key === 'End' || event.key === 'Enter') {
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
      if (navigationFrameRef.current !== null) {
        window.cancelAnimationFrame(navigationFrameRef.current);
      }

      window.clearTimeout(suppressClickTimerRef.current);
      window.clearTimeout(returnTimerRef.current);
      window.clearTimeout(clearTimerRef.current);
    };
  }, [paintProgress]);

  useEffect(() => {
    const sequenceId = sequenceRef.current + 1;
    sequenceRef.current = sequenceId;

    let active = true;
    const isCurrent = () => active && sequenceRef.current === sequenceId;

    const clearSequence = () => {
      animationsRef.current.forEach((animation) => {
        try {
          animation.cancel();
        } catch {
          // A finished or detached animation can already be inactive.
        }
      });
      animationsRef.current = [];

      startupTimeoutsRef.current.forEach((timeoutId) => {
        window.clearTimeout(timeoutId);
      });
      startupTimeoutsRef.current = [];
    };

    clearSequence();

    const stage = stageRef.current;
    const dots = dotsRef.current;
    const dotItems = dots ? Array.from(dots.children) : [];
    const orb = orbRef.current;
    const content = loginContentRef.current;
    const track = trackRef.current;
    const link = linkRef.current;

    if (!stage || !dots || !orb || !content) {
      return () => {
        active = false;
      };
    }

    if (error) {
      waveStartedAtRef.current = null;
      dots.hidden = true;
      content.classList.add('is-ready', 'has-error');
      content.setAttribute('aria-hidden', 'false');

      return () => {
        active = false;
        clearSequence();
      };
    }

    if (!track || !link) {
      return () => {
        active = false;
      };
    }

    const reducedMotion = Boolean(
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
    );
    const supportsAnimations = (
      dotItems.length === 3 &&
      dotItems.every((dot) => typeof dot.animate === 'function') &&
      typeof orb.animate === 'function' &&
      typeof track.animate === 'function'
    );

    const animate = (element, keyframes, options) => {
      const animation = element.animate(keyframes, options);
      animationsRef.current.push(animation);
      return animation;
    };

    const wait = (duration) => new Promise((resolve) => {
      const timeoutId = window.setTimeout(() => {
        startupTimeoutsRef.current = startupTimeoutsRef.current.filter(
          (item) => item !== timeoutId,
        );
        resolve(isCurrent());
      }, duration);

      startupTimeoutsRef.current.push(timeoutId);
    });

    const setLoginReady = () => {
      content.classList.add('is-ready');
      content.classList.remove('has-error');
      content.setAttribute('aria-hidden', 'false');
      link.tabIndex = 0;
      track.classList.add('is-entered');
      track.style.clipPath = 'inset(0 0 0 0 round 999px)';
      dots.hidden = true;
      orb.hidden = true;
    };

    dots.hidden = false;
    dots.classList.remove('is-settling');
    dotItems.forEach((dot) => {
      dot.style.removeProperty('opacity');
      dot.style.removeProperty('transform');
      dot.getAnimations?.().forEach((animation) => animation.cancel());
    });

    orb.hidden = true;
    orb.classList.remove('is-logo');
    orb.style.left = '50%';
    orb.style.top = '50%';
    orb.style.opacity = '0';
    orb.style.transform = 'translate(-50%,-50%) scale(.1)';

    content.classList.remove('is-ready', 'has-error');
    content.setAttribute('aria-hidden', 'true');
    track.tabIndex = -1;
    track.classList.remove('is-entered', 'is-success', 'is-dragging');
    track.style.clipPath = 'inset(0 100% 0 0 round 999px)';
    phaseRef.current = 'idle';
    setPhase('idle');
    paintProgress(0);

    if (isBootstrapping) {
      if (!reducedMotion && supportsAnimations) {
        if (waveStartedAtRef.current === null) {
          waveStartedAtRef.current = performance.now();
        }

        const elapsed = Math.max(
          0,
          performance.now() - waveStartedAtRef.current,
        );
        const wavePhase = elapsed % DOT_WAVE_DURATION;

        dotItems.forEach((dot, index) => {
          const animation = animate(dot, DOT_WAVE_FRAMES[index], {
            duration: DOT_WAVE_DURATION,
            iterations: Infinity,
            fill: 'both',
            easing: 'linear',
          });

          animation.pause();
          animation.currentTime = wavePhase;
          animation.play();
        });
      }

      return () => {
        active = false;
        clearSequence();
      };
    }

    const waveStartedAt = waveStartedAtRef.current;
    const waveElapsed = waveStartedAt === null
      ? null
      : Math.max(0, performance.now() - waveStartedAt);

    if (reducedMotion || !supportsAnimations || waveElapsed === null) {
      waveStartedAtRef.current = null;
      setLoginReady();

      return () => {
        active = false;
        clearSequence();
      };
    }

    const wavePhase = waveElapsed % DOT_WAVE_DURATION;

    const revealLogin = async () => {
      dots.classList.add('is-settling');

      const finalWave = dotItems.map((dot, index) => {
        const animation = animate(
          dot,
          DOT_WAVE_FRAMES[index],
          {
            duration: DOT_WAVE_DURATION,
            iterations: 1,
            fill: 'both',
            easing: 'linear',
          },
        );

        animation.pause();
        animation.currentTime = wavePhase;
        animation.play();

        return animation;
      });

      const waveResults = await Promise.all(
        finalWave.map((animation) => animation.finished.then(() => true).catch(() => false)),
      );

      if (!isCurrent() || waveResults.some((result) => !result)) {
        return;
      }

      waveStartedAtRef.current = null;
      orb.hidden = false;

      const convergence = [
        animate(
          dotItems[0],
          [
            { transform: 'scale(1.72)', opacity: 1, filter: 'brightness(1.16)' },
            { transform: 'translateX(17px) scale(.04)', opacity: 0, filter: 'brightness(.9)' },
          ],
          { duration: 620, easing: 'cubic-bezier(.22,.72,.18,1)', fill: 'forwards' },
        ),
        animate(
          dotItems[1],
          [
            { transform: 'scale(.78)', opacity: .48, filter: 'brightness(.9)' },
            { transform: 'scale(.04)', opacity: 0, filter: 'brightness(.9)' },
          ],
          { duration: 580, easing: 'cubic-bezier(.22,.72,.18,1)', fill: 'forwards' },
        ),
        animate(
          dotItems[2],
          [
            { transform: 'translateX(-17px) scale(.78)', opacity: .48, filter: 'brightness(.9)' },
            { transform: 'translateX(-17px) scale(.04)', opacity: 0, filter: 'brightness(.9)' },
          ],
          { duration: 620, easing: 'cubic-bezier(.22,.72,.18,1)', fill: 'forwards' },
        ),
        animate(
          orb,
          [
            { transform: 'translate(-50%,-50%) scale(.04)', opacity: 0 },
            { transform: 'translate(-50%,-50%) scale(1)', opacity: 1 },
          ],
          { duration: 680, easing: 'cubic-bezier(.22,.72,.18,1)', fill: 'forwards' },
        ),
      ];

      const convergenceResults = await Promise.all(
        convergence.map((animation) => animation.finished.then(() => true).catch(() => false)),
      );

      if (!isCurrent() || convergenceResults.some((result) => !result)) {
        return;
      }

      dots.hidden = true;
      orb.style.transform = 'translate(-50%,-50%) scale(1)';
      orb.style.opacity = '1';

      const stageRect = stage.getBoundingClientRect();
      const trackRect = track.getBoundingClientRect();
      const thumbSize = thumbRef.current?.getBoundingClientRect().width || 58;
      const targetX = (
        trackRect.left - stageRect.left + 1 + 5 + thumbSize / 2
      );
      const targetY = trackRect.top - stageRect.top + trackRect.height / 2;
      const deltaX = targetX - stageRect.width / 2;
      const deltaY = targetY - stageRect.height / 2;

      orb.style.left = (stageRect.width / 2) + 'px';
      orb.style.top = (stageRect.height / 2) + 'px';

      const flight = animate(
        orb,
        [
          { transform: 'translate(-50%,-50%) translate3d(0,0,0) scale(1)' },
          {
            transform: 'translate(-50%,-50%) translate3d(' +
              (deltaX * .52) + 'px,' + (deltaY * .52 - 22) + 'px,0) scale(1.035)',
            offset: .56,
          },
          {
            transform: 'translate(-50%,-50%) translate3d(' +
              deltaX + 'px,' + deltaY + 'px,0) scale(1)',
          },
        ],
        { duration: 1120, easing: 'cubic-bezier(.22,.68,.18,1)', fill: 'forwards' },
      );

      const flightFinished = await flight.finished.then(() => true).catch(() => false);
      if (!isCurrent() || !flightFinished) {
        return;
      }

      flight.cancel();
      orb.style.left = targetX + 'px';
      orb.style.top = targetY + 'px';
      orb.style.transform = 'translate(-50%,-50%) scale(1)';
      orb.style.opacity = '1';
      orb.classList.add('is-logo');

      if (!(await wait(260)) || !isCurrent()) {
        return;
      }

      content.classList.add('is-ready');
      content.setAttribute('aria-hidden', 'false');
      link.tabIndex = 0;

      const revealTrack = animate(
        track,
        [
          { clipPath: 'inset(0 100% 0 0 round 999px)' },
          { clipPath: 'inset(0 0 0 0 round 999px)' },
        ],
        { duration: 390, easing: 'cubic-bezier(.18,.76,.22,1)', fill: 'forwards' },
      );

      const trackRevealed = await revealTrack.finished.then(() => true).catch(() => false);
      if (!isCurrent() || !trackRevealed) {
        return;
      }

      track.style.clipPath = 'inset(0 0 0 0 round 999px)';
      revealTrack.cancel();
      track.classList.add('is-entered');

      if (!(await wait(190)) || !isCurrent()) {
        return;
      }

      orb.getAnimations().forEach((animation) => animation.cancel());
      orb.style.opacity = '0';
    };

    revealLogin();

    return () => {
      active = false;
      sequenceRef.current += 1;
      clearSequence();
    };
  }, [error, isBootstrapping, paintProgress]);

  const label = phase === 'success'
    ? 'Готово'
    : invitationPending
      ? 'Проведите для принятия приглашения'
      : 'Проведите для входа';

  return (
    <main ref={stageRef} className="login-screen login-screen-swipe">
      <h1 className="sr-only">Вход через Telegram</h1>

      <div ref={dotsRef} className="login-startup-dots" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>

      <div ref={orbRef} className="login-startup-orb" aria-hidden="true" hidden>
        <img src="/telegram-logo-reference.svg" alt="" draggable="false" />
      </div>

      <div
        ref={loginContentRef}
        className={'telegram-login-content' + (error ? ' has-error' : '')}
        aria-hidden="true"
      >
        {error ? (
          <div className="telegram-login-error" role="alert">
            <span>{error}</span>
            <button type="button" onClick={onRetry}>
              Повторить
            </button>
          </div>
        ) : (
          <>
            <a
              ref={(element) => {
                linkRef.current = element;
                trackRef.current = element;
              }}
              className={'telegram-swipe' + (phase !== 'idle' ? ' is-success' : '')}
              href={API_BASE_URL + '/auth/telegram/login'}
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
                <img
                  className="telegram-swipe-logo"
                  src="/telegram-logo-reference.svg"
                  alt=""
                  draggable="false"
                />
                <Icon
                  name="check"
                  size={27}
                  weight="bold"
                  className="telegram-swipe-check"
                />
              </span>
            </a>

            <span id="telegram-swipe-help" className="sr-only">
              Переместите круг слева направо, чтобы войти через Telegram. Также можно нажать Enter или пробел.
            </span>
            <span
              className="sr-only"
              role="status"
              aria-live="polite"
              aria-atomic="true"
            >
              {phase === 'success' ? 'Вход подтверждён.' : ''}
            </span>
          </>
        )}
      </div>
    </main>
  );
}

export default LoginPage;
