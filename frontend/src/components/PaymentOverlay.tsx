import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Lock } from 'react-feather';
import { formatZAR } from '../lib/format';
import { usePresence } from '../lib/motion';

interface Props {
  active: boolean;
  total?: number;
  mode?: 'stripe' | 'sandbox';
}

const STAGES = [
  'Encrypting your details',
  'Reserving your pieces in the atelier',
  'Opening the secure payment window',
];

export function PaymentOverlay({ active, total, mode = 'stripe' }: Props) {
  const [stage, setStage] = useState(0);
  const present = usePresence(active);

  useEffect(() => {
    if (!active) return;
    setStage(0);
    const timer = window.setInterval(() => {
      setStage((current) => (current + 1) % STAGES.length);
    }, 1800);
    return () => window.clearInterval(timer);
  }, [active]);

  useEffect(() => {
    if (!active) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previous;
    };
  }, [active]);

  if (!present) return null;

  const closing = !active;
  const stageText = mode === 'sandbox' && stage === 2 ? 'Confirming your sandbox payment' : STAGES[stage];

  return createPortal(
    <div
      className={`mp-payment-overlay ${closing ? 'is-closing' : ''}`}
      role="dialog"
      aria-modal="true"
      aria-label="Processing payment"
      aria-busy={!closing}
    >
      <div className="mp-payment-splash">
        <div className="mp-payment-orb">
          <span className="mp-payment-spinner" aria-hidden="true" />
          <Lock size={24} />
        </div>

        <div className="mp-eyebrow">Mpinge&apos;s · Secure Checkout</div>
        <h2 className="mp-serif mp-payment-title">Securing your order</h2>

        <p key={stageText} className="mp-payment-status mp-state-swap">
          {stageText}
        </p>

        <div className="mp-payment-track" aria-hidden="true">
          <span key={stage} className="mp-payment-progress" />
        </div>

        {typeof total === 'number' && (
          <div className="mp-payment-total">
            <span>Order total</span>
            <strong>{formatZAR(total)}</strong>
          </div>
        )}

        <div className="mp-payment-note">
          <Lock size={12} />
          <span>AES-256 encrypted · Stripe-secured ZAR</span>
        </div>
        <p className="mp-payment-keep">Please keep this window open — this usually takes a few seconds.</p>
      </div>
    </div>,
    document.body,
  );
}
