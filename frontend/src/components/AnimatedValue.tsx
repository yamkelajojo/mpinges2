import { prefersReducedMotion } from '../lib/motion';

interface Props {
  value: string | number;
  className?: string;
  live?: boolean;
}

export function AnimatedValue({ value, className = '', live = false }: Props) {
  const animate = !prefersReducedMotion();
  return (
    <span
      key={String(value)}
      className={`${animate ? 'mp-value-pop' : ''} ${className}`.trim()}
      aria-live={live ? 'polite' : undefined}
    >
      {value}
    </span>
  );
}
