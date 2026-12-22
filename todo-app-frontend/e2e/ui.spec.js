import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

async function openLoginPage(page) {
  await page.route('**/api/health/ready', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'ready',
        database: 'ok',
        cache: 'ok',
      }),
    });
  });

  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Authentication required' }),
    });
  });

  await page.goto('/');
  await expect(page.locator('.telegram-login-content'))
    .toHaveClass(/is-ready/, { timeout: 15000 });
  await expect(
    page.getByRole('link', { name: /проведите для входа/i }),
  ).toBeVisible();
}

test('shows the three animated dots while backend readiness is pending', async ({ page }) => {
  let releaseReadiness;
  const readinessGate = new Promise((resolve) => {
    releaseReadiness = resolve;
  });

  await page.route('**/api/health/ready', async (route) => {
    await readinessGate;
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'ready',
        database: 'ok',
        cache: 'ok',
      }),
    });
  });

  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Authentication required' }),
    });
  });

  await page.goto('/');
  await page.waitForRequest((request) => request.url().endsWith('/api/health/ready'));

  const dots = page.locator('.login-startup-dots');
  await expect(dots).toBeVisible();
  await expect(dots.locator('span')).toHaveCount(3);
  await expect(page.locator('.telegram-login-content')).toHaveAttribute(
    'aria-hidden',
    'true',
  );

  const waveAnimations = await dots.locator('span').evaluateAll((items) => (
    items.map((item) => item.getAnimations().map((animation) => {
      const timing = animation.effect.getTiming();
      const peaks = animation.effect.getKeyframes()
        .filter((frame) => frame.transform === 'scale(1.72)')
        .map((frame) => frame.offset);

      return {
        duration: timing.duration,
        iterations: timing.iterations,
        peaks,
      };
    }))
  ));

  expect(waveAnimations).toEqual([
    [{ duration: 3000, iterations: Infinity, peaks: [0, 1] }],
    [{ duration: 3000, iterations: Infinity, peaks: [0.25, 0.75] }],
    [{ duration: 3000, iterations: Infinity, peaks: [0.5] }],
  ]);

  releaseReadiness();
});

test('continues the active startup wave and converges at its next cycle boundary', async ({ page }) => {
  let releaseReadiness;
  const readinessGate = new Promise((resolve) => {
    releaseReadiness = resolve;
  });

  await page.route('**/api/health/ready', async (route) => {
    await readinessGate;
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'ready',
        database: 'ok',
        cache: 'ok',
      }),
    });
  });

  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Authentication required' }),
    });
  });

  await page.goto('/');
  await page.waitForRequest((request) => request.url().endsWith('/api/health/ready'));

  const firstDot = page.locator('.login-startup-dots span').first();

  await expect.poll(async () => firstDot.evaluate((element) => {
    const animation = element.getAnimations()[0];
    const phase = animation ? Number(animation.currentTime ?? 0) % 3000 : 0;
    return phase > 1000 && phase < 1800;
  }), { timeout: 6000, interval: 25 }).toBe(true);

  const phaseBeforeResponse = await firstDot.evaluate((element) => {
    const animation = element.getAnimations()[0];
    return Number(animation.currentTime ?? 0) % 3000;
  });

  releaseReadiness();

  await expect.poll(() => firstDot.evaluate((element) => {
    const animation = element.getAnimations()[0];
    return animation?.effect?.getTiming().iterations ?? null;
  }), { timeout: 1500, interval: 25 }).toBe(1);

  const phaseAfterResponse = await firstDot.evaluate((element) => {
    const animation = element.getAnimations()[0];
    return Number(animation.currentTime ?? 0);
  });

  expect(phaseAfterResponse).toBeGreaterThanOrEqual(phaseBeforeResponse - 50);
  expect(phaseAfterResponse).toBeLessThan(phaseBeforeResponse + 300);

  const remainingCycleTime = 3000 - phaseAfterResponse;
  await expect.poll(
    () => page.locator('.login-startup-orb').evaluate((orb) => orb.hidden),
    { timeout: remainingCycleTime + 1000, interval: 25 },
  ).toBe(false);
});

test('login screen exposes an accessible Telegram swipe control', async ({ page }) => {
  await openLoginPage(page);

  const telegramLoginLink = page.getByRole('link', {
    name: /проведите для входа/i,
  });
  await expect(telegramLoginLink).toHaveAttribute('href', '/api/auth/telegram/login');
  await expect(telegramLoginLink).toHaveAttribute('target', '_top');
  await expect(page.getByText('Проведите для входа')).toBeVisible();

  const telegramLogo = page.locator('.telegram-swipe-logo');
  await expect(telegramLogo).toHaveAttribute('src', '/telegram-logo-reference.svg');
  await expect.poll(() => telegramLogo.evaluate((image) => image.complete && image.naturalWidth))
    .toBe(1000);

  const accessibility = await new AxeBuilder({ page }).analyze();
  expect(accessibility.violations).toEqual([]);
});

test('login screen stays centered and usable on common viewport sizes', async ({ page }) => {
  await openLoginPage(page);

  for (const viewport of [
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
    { width: 320, height: 700 },
  ]) {
    await page.setViewportSize(viewport);
    const dimensions = await page.evaluate(() => {
      const control = document.querySelector('.telegram-swipe').getBoundingClientRect();
      return {
        viewport: document.documentElement.clientWidth,
        content: document.documentElement.scrollWidth,
        centerDelta: Math.abs(control.x + control.width / 2 - window.innerWidth / 2),
      };
    });

    expect(dimensions.content, `Horizontal overflow at ${viewport.width}px`)
      .toBeLessThanOrEqual(dimensions.viewport + 1);
    expect(dimensions.centerDelta, `Control is off-center at ${viewport.width}px`)
      .toBeLessThanOrEqual(1);
  }
});

test('login swipe has visible keyboard focus', async ({ page }) => {
  await openLoginPage(page);
  await page.keyboard.press('Tab');

  const focusState = await page.evaluate(() => {
    const element = document.activeElement;
    if (!element) return { tag: '', hasOutline: false };
    return {
      tag: element.tagName.toLowerCase(),
      hasOutline: window.getComputedStyle(element).outlineStyle !== 'none',
    };
  });

  expect(focusState.tag).toBe('a');
  expect(focusState.hasOutline).toBe(true);
});

test('partial swipe resets and completed swipe starts the server-side OIDC redirect', async ({ page }) => {
  await openLoginPage(page);

  await page.route('**/api/auth/telegram/login', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/html',
      body: 'Telegram authorization request received',
    });
  });

  const control = page.locator('.telegram-swipe');
  const thumb = page.locator('.telegram-swipe-thumb');
  const initialThumb = await thumb.boundingBox();
  const controlBounds = await control.boundingBox();

  await page.mouse.move(
    initialThumb.x + initialThumb.width / 2,
    initialThumb.y + initialThumb.height / 2,
  );
  await page.mouse.down();
  await page.mouse.move(
    initialThumb.x + initialThumb.width / 2 + 45,
    initialThumb.y + initialThumb.height / 2,
    { steps: 5 },
  );
  await page.mouse.up();

  await expect.poll(async () => thumb.evaluate((element) => {
    const controlElement = element.closest('.telegram-swipe');
    return Number(controlElement.style.getPropertyValue('--swipe-progress'));
  })).toBe(0);
  await expect(control).not.toHaveClass(/is-success/);

  const resetThumb = await thumb.boundingBox();
  await page.mouse.move(
    resetThumb.x + resetThumb.width / 2,
    resetThumb.y + resetThumb.height / 2,
  );
  await page.mouse.down();
  await page.mouse.move(
    controlBounds.x + controlBounds.width - 15,
    resetThumb.y + resetThumb.height / 2,
    { steps: 15 },
  );
  await page.mouse.up();

  await page.waitForURL(/\/api\/auth\/telegram\/login$/, { timeout: 4000 });
  await expect(page.getByText('Telegram authorization request received')).toBeVisible();
});
