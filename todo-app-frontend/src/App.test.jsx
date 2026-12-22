import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';

import Icon from './components/Icon';
import LoginPage from './components/LoginPage';
import { API_BASE_URL } from './api/client';

describe('TaskTracker interface primitives', () => {
  it('renders the requested Phosphor icon with decorative semantics', () => {
    render(<Icon name="tasks" size={20} />);
    expect(screen.getByTestId('icon-tasks')).toBeInTheDocument();
    expect(screen.getByTestId('icon-tasks')).toHaveAttribute('aria-hidden', 'true');
  });

  it('does not silently replace an unknown icon with an unrelated one', () => {
    const warning = vi.spyOn(console, 'warn').mockImplementation(() => {});
    const { container } = render(<Icon name="not-a-real-icon" />);
    expect(container.querySelector('svg')).not.toBeInTheDocument();
    expect(warning).toHaveBeenCalledWith('Unknown TaskTracker icon: not-a-real-icon');
    warning.mockRestore();
  });

  it('renders a minimal Telegram swipe control without product branding', () => {
    const { container } = render(<LoginPage error={null} onRetry={vi.fn()} invitationPending={false} />);

    const telegramLoginLink = screen.getByRole('link', {
      name: /проведите для входа/i,
    });

    expect(telegramLoginLink).toHaveAttribute(
      'href',
      `${API_BASE_URL}/auth/telegram/login`,
    );
    expect(telegramLoginLink).toHaveAttribute('target', '_top');
    expect(screen.getByText('Проведите для входа')).toBeInTheDocument();
    expect(screen.getByText(/переместите круг слева направо/i)).toBeInTheDocument();
    const telegramLogo = container.querySelector('.telegram-swipe-logo');
    expect(telegramLogo).toHaveAttribute('src', '/telegram-logo-reference.svg');
    expect(telegramLogo).toHaveAttribute('alt', '');
    expect(screen.queryByTestId('icon-telegram')).not.toBeInTheDocument();
    expect(screen.queryByText(/tasktracker/i)).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Вход через Telegram' })).toHaveClass('sr-only');
  });

  it('shows the success state when the swipe is completed with the keyboard', () => {
    const { container } = render(
      <LoginPage error={null} onRetry={vi.fn()} invitationPending={false} />,
    );
    const link = screen.getByRole('link', { name: /проведите для входа/i });

    fireEvent.keyDown(link, { key: 'End' });

    expect(link).toHaveClass('is-success');
    expect(screen.getByText('Готово')).toBeInTheDocument();
    expect(container.querySelector('[data-testid="icon-check"]')).toBeInTheDocument();
  });
});
