import { useEffect, useId, useRef, useState } from "react";
import type { ReactNode } from "react";

/**
 * An "i" button that opens a short explanation next to it, and closes again on a second press,
 * Escape, or a press anywhere else. Works by touch as well as with a mouse or keyboard.
 */
export function InfoTip({
  label,
  title,
  children,
}: {
  /** What the button says to screen readers, e.g. "More about coming back the same way". */
  label: string;
  title?: string;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const root = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    function onPointer(event: PointerEvent) {
      if (root.current && !root.current.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open]);

  return (
    <span className="info-tip" ref={root}>
      <button
        type="button"
        className="info-tip-button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((current) => !current)}
      >
        i
      </button>
      {open && (
        <span id={id} role="note" className="info-tip-panel">
          {title && <strong>{title}</strong>}
          {children}
        </span>
      )}
    </span>
  );
}
