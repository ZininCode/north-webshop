import { useEffect, useRef } from 'react';
import type { MouseEvent, ReactNode } from 'react';

interface ModalProps {
  id?: string;
  className: string;
  labelledBy: string;
  onClose: () => void;
  /** While false (for example during a save), Escape and backdrop clicks do nothing. */
  canClose?: boolean;
  children: ReactNode;
}

/** A native modal dialog. Focus returns to the element that opened it. */
export function Modal({ id, className, labelledBy, onClose, canClose = true, children }: ModalProps) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const element = dialog.current;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    element?.showModal();
    return () => {
      element?.close();
      if (opener?.isConnected) opener.focus();
    };
  }, []);

  return (
    <dialog
      ref={dialog}
      id={id}
      className={className}
      aria-labelledby={labelledBy}
      onCancel={(event) => {
        event.preventDefault();
        if (canClose) onClose();
      }}
      onClick={(event) => {
        if (canClose && event.target === dialog.current && isOutside(event, dialog.current)) onClose();
      }}
    >
      {children}
    </dialog>
  );
}

function isOutside(event: MouseEvent, element: HTMLElement): boolean {
  const box = element.getBoundingClientRect();
  return (
    event.clientX < box.left ||
    event.clientX > box.right ||
    event.clientY < box.top ||
    event.clientY > box.bottom
  );
}
