import React, { useEffect, useRef, useState } from 'react';

import Icon from './Icon';
import './ConfirmationDialog.css';


function ConfirmationDialog({
  open,
  eyebrow = 'Подтверждение',
  title,
  description,
  confirmLabel = 'Подтвердить',
  cancelLabel = 'Отмена',
  danger = false,
  onConfirm,
  onClose,
}) {
  const [pending, setPending] = useState(false);
  const cancelRef = useRef(null);

  useEffect(() => {
    if (!open) {
      return undefined;
    }

    const previousActiveElement = document.activeElement;
    document.body.style.overflow = 'hidden';
    cancelRef.current?.focus();

    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !pending) {
        onClose();
      }
    };

    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = '';
      previousActiveElement?.focus?.();
    };
  }, [open, pending, onClose]);

  if (!open) {
    return null;
  }

  const handleConfirm = async () => {
    if (pending) {
      return;
    }

    setPending(true);

    try {
      await onConfirm();
      setPending(false);
      onClose();
    } catch {
      setPending(false);
    }
  };

  return (
    <div
      className="confirm-overlay"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !pending) {
          onClose();
        }
      ���q�^