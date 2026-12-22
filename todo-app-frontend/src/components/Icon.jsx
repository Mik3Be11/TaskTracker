import React from 'react';
import {
  ArrowUpRight,
  ArrowsClockwise,
  CalendarBlank,
  CaretDown,
  CaretRight,
  Check,
  Clock,
  Copy,
  DotsThree,
  Funnel,
  GearSix,
  MagnifyingGlass,
  Plus,
  SignOut,
  SquaresFour,
  Tag,
  TelegramLogo,
  User,
  UsersThree,
  Warning,
} from '@phosphor-icons/react';

const ICONS = {
  tasks: SquaresFour,
  categories: Tag,
  team: UsersThree,
  settings: GearSix,
  chevronDown: CaretDown,
  chevronRight: CaretRight,
  plus: Plus,
  logout: SignOut,
  user: User,
  search: MagnifyingGlass,
  filter: Funnel,
  calendar: CalendarBlank,
  clock: Clock,
  check: Check,
  alert: Warning,
  telegram: TelegramLogo,
  arrowUpRight: ArrowUpRight,
  dots: DotsThree,
  copy: Copy,
  refresh: ArrowsClockwise,
};

function Icon({ name, size = 18, weight = 'regular', className = '' }) {
  const IconComponent = ICONS[name];

  if (!IconComponent) {
    if (import.meta.env.DEV) {
      console.warn('Unknown TaskTracker icon: ' + name);
    }
    return null;
  }

  return (
    <IconComponent
      aria-hidden="true"
      className={className}
      data-icon={name}
      data-testid={"icon-" + name}
      data-testid={"icon-" + name}
      focusable="false"
      size={size}
      weight={weight}
    />
  );
}

export default Icon;
