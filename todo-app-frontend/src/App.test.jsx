import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';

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

  it('presents the Telegram sign-in action and a clear explanation', () => {
    render(<LoginPage error={null} onRetry={vi.fn()} invitationPending={false} />);
    expect(screen.getByRole('heading', { name: 'Войдите в TaskTracker' })).toBeInTheDocument();
    const telegramLoginLink = screen.getByRole('link', {
      name: /продолжить через telegram/i,
    });
    expect(telegramLoginLink).toHaveAttribute(
      'href',
      `${API_BASE_URL}/auth/telegram/login`,
    );
    expect(telegramLoginLink).toHaveAttribute('target', '_top');
    expect(screen.getByText(/личные и командные задачи/i)).toBeInTheDocument();
  });
});
