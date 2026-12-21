import React, { useEffect, useRef, useState } from 'react';

import Icon from './Icon';\nimport './ConfirmationDialog.css';


function ConfirmationDialog({
  open,
  eyebrow = 'ПОДТВЕРЖДЕНИЕ',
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
  const confirmRef = useRef(null);

  useEffect(() => {
    if (!open) {
      return undefined;
    }

    const previousActiveElement = document.activeElement;
    document.body.style.overflow = 'hidden';
    confirmRef.current?.focus();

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
      onClose();
    } finally {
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
      }}
    >
      <section
        className="confirm-dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-title"
        aria-describedby="confirm-dialog-description"
      >
        <div className={danger ? 'confirm-dialog-mark danger' : 'confirm-dialog-mark'}>
          <Icon name={danger ? 'alert' : 'check'} size={19} />
        </div>

        <p className="confirm-dialog-eyebrow">{eyebrow}</p>
        <h2 id="confirm-dialog-title">{title}</h2>
        <p id="confirm-dialog-description" className="confirm-dialog-description">
          {description}
        </p>

        <div className="confirm-dialog-actions">
          <button
            ref={cancelRef}
            className="confirm-cancel-button"
            type="button"
            disabled={pending}
            onClick={onClose}
          >
            {cancelLabel}
          </button>

          <button
            ref={confirmRef}
            className={danger ? 'confirm-submit-button danger' : 'confirm-submit-button'}
            type="button"
            disabled={pending}
            onClick={handleConfirm}
          >
            {pending ? 'Выполняем…' : confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}

export default ConfirmationDialog;
