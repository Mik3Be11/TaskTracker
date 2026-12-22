import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

async function mockUnauthenticatedApi(page) {
  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Authentication required' }),
    });
  });
}

async function mockAuthenticatedApi(page) {
  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 'ui-test-user',
        display_name: 'Тестовый пользователь',
        avatar_url: null,
      }),
    });
  });

  await page.route('**/api/workspaces', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([{
          id: 'ui-test-workspace',
          name: 'Личное пространство',
          kind: 'personal',
          role: 'owner',
          created_at: '2026-01-01T00:00:00Z',
        }]),
      });
      return;
    }
    await route.fallback();
  });

  await page.route('**/api/workspaces/members', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([]),
    });
  });

  await page.route('**/api/tasks/summary', async (route) => {
    await route.fu���q�^