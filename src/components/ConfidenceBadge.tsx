import { useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { Person } from "../types";
import { confidenceLabel, confidenceReason, isUncertain } from "../lib/family";

interface ConfidenceBadgeProps {
  person: Person;
  compact?: boolean;
}

export function ConfidenceBadge({ person, compact = false }: ConfidenceBadgeProps) {
  const [open, setOpen] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const reasonRef = useRef<HTMLSpanElement>(null);
  const [box, setBox] = useState({ top: 0, left: 0, width: 280 });
  const reasonId = useId();
  const uncertain = isUncertain(person);
  const reason = uncertain ? confidenceReason(person) : "";

  useLayoutEffect(() => {
    if (!open) return;
    const place = () => {
      const anchor = buttonRef.current?.getBoundingClientRect();
      if (!anchor) return;
      const width = Math.min(320, window.innerWidth - 24);
      const height = reasonRef.current?.offsetHeight ?? 96;
      let left = anchor.left;
      if (left + width > window.innerWidth - 12) left = window.innerWidth - width - 12;
      if (left < 12) left = 12;
      let top = anchor.bottom + 6;
      if (top + height > window.innerHeight - 12) top = Math.max(12, anchor.top - height - 6);
      setBox({ top, left, width });
    };
    place();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [open, reason]);

  if (!uncertain) return null;

  return (
    <span
      className="confidence-wrap"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        ref={buttonRef}
        type="button"
        className={compact ? "confidence-warn is-compact" : "confidence-warn"}
        aria-expanded={open}
        aria-describedby={open ? reasonId : undefined}
        title={reason}
        onClick={(event) => {
          event.stopPropagation();
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      >
        <span aria-hidden="true">⚠</span>
        {compact ? <span className="sr-only">{confidenceLabel(person)}</span> : confidenceLabel(person)}
      </button>
      {open
        ? createPortal(
            <span
              ref={reasonRef}
              className="confidence-reason"
              id={reasonId}
              role="tooltip"
              style={{ top: box.top, left: box.left, width: box.width }}
            >
              {reason}
            </span>,
            document.body,
          )
        : null}
    </span>
  );
}
