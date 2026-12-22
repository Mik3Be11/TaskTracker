import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

async function openLoginPage(page) {
  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Authentication required' }),
    });
  });

  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Войдите в TaskTracker' })).toBeVisible();
}

test('login screen exposes a clear Telegram sign-in action and has no axe violations', async ({ page }) => {
  await openLoginPage(page);
  const telegramLoginLink = page.getByRole('link', { name: /продолжить через telegram/i });
  await expect(telegramLoginLink).toBeVisible();
  await expect(telegramLoginLink).toHaveAttribute('href', '/api/auth/telegram/login');
  await expect(telegramLoginLink).toHaveAttribute('target', '_top');

  const accessibility = await new AxeBuilder({ page }).analyze();
  expect(accessibility.violations).toEqual([]);
});

test('login screen remains usable on common viewport sizes', async ({ page }) => {
  await openLoginPage(page);

  for (const viewport of [
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
    { width: 320, height: 700 },
  ]) {
    await page.setViewportSize(viewport);
    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      content: document.documentElement.scrollWidth,
    }));
    expect(dimensions.content, `Horizontal overflow at ${viewport.width}px`)
      .toBeLessThanOrEqual(dimensions.viewport + 1);
  }
});

test('login screen has visible keyboard focus', async ({ page }) => {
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

  expect(focusState.tag).not.toBe('body');
  expect(focusState.hasOutline).toBe(true);
});

test('following the Telegram login link starts the server-side OIDC redirect', async ({ page }) => {
  await openLoginPage(page);

  await page.route('**/api/auth/telegram/login', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'text/html',
      body: 'Telegram authorization request received',
    });
  });

  await page.getByRole('link', { name: /продолжить через telegram/i }).click();
  await expect(page).toHaveURL(/\/api\/auth\/telegram\/login$/);
  await expect(page.getByText('Telegram authorization request received')).toBeVisible();
});
