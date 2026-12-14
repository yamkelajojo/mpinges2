import { useEffect, useState } from 'react';
import { flushSync } from 'react-dom';

/**
 * Central motion system for the boutique frontend.
 *
 * One easing, one duration scale, one reduced-motion contract.
 * CSS mirrors these tokens as --mp-dur-* / --mp-ease; keep both in sync.
 */

export const MOTION = {
  fast: 180,
  base: 320,
  slow: 450,
  reveal: 560,
  stagger: 45,
} as const;

export const MOTION_EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';

export const MOTION_STAGGER_MAX = 260;

export function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || !window.matchMedia) return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function staggerDelay(index: number, step: number = MOTION.stagger, max: number = MOTION_STAGGER_MAX): number {
  if (prefersReducedMotion()) return 0;
  return Math.min(index * step, max);
}

type DocumentWithTransitions = Document & {
  startViewTransition?: (callback: () => void) => { finished: Promise<void> };
};

/**
 * Runs a state update through the browser's View Transitions API when
 * available so layout changes cross-fade instead of jumping. Falls back to
 * the plain update (with reduced-motion respected) everywhere else.
 */
export function transitionLayout(update: () => void): void {
  const doc = document as DocumentWithTransitions;
  if (typeof doc.startViewTransition !== 'function' || prefersReducedMotion()) {
    update();
    return;
  }
  doc.startViewTransition(() => {
    flushSync(update);
  });
}

/**
 * Keeps an element mounted for the exit animation so overlays, drawers and
 * toasts never vanish abruptly. Returns true while present (including exit).
 */
export function usePresence(open: boolean, exitMs: number = MOTION.slow): boolean {
  const [mounted, setMounted] = useState(open);

  useEffect(() => {
    if (open) {
      setMounted(true);
      return;
    }
    if (!mounted) return;
    const timer = window.setTimeout(() => setMounted(false), prefersReducedMotion() ? 0 : exitMs);
    return () => window.clearTimeout(timer);
  }, [open, mounted, exitMs]);

  return mounted;
}
