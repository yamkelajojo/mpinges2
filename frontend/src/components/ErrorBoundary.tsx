import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Link } from 'react-router-dom';

interface Props {
  children: ReactNode;
  /** Optional label used in the fallback copy, e.g. "the checkout". */
  area?: string;
}

interface State {
  error: Error | null;
  resetKey: number;
}

/**
 * Catches render errors so one broken component does not blank the whole app.
 *
 * The storefront has no server-rendered shell: an exception in a page renders
 * nothing at all, which reads as "the shop is down". This keeps the rest of the
 * app (header, cart, navigation) usable and offers a retry.
 */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null, resetKey: 0 };

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Surface it in the console for development; a real app would report here.
    console.error('[ErrorBoundary]', error, info.componentStack);
  }

  componentDidUpdate(prev: Props) {
    // Reset when the guarded subtree changes identity (e.g. a route change).
    if (prev.area !== this.props.area && this.state.error) {
      this.setState({ error: null, resetKey: this.state.resetKey + 1 });
    }
  }

  render() {
    if (this.state.error) {
      const area = this.props.area ?? 'this part of the site';
      return (
        <div style={{ padding: '48px 20px', maxWidth: 560, margin: '0 auto', textAlign: 'center' }}>
          <p style={{ letterSpacing: '0.18em', textTransform: 'uppercase', fontSize: 11, opacity: 0.7 }}>
            Something went wrong
          </p>
          <h1 style={{ margin: '10px 0 14px', fontSize: 26 }}>
            We could not load {area}
          </h1>
          <p style={{ opacity: 0.75, lineHeight: 1.6 }}>
            Your bag is safe. Try again, or go back to the shop and continue from there.
          </p>
          <div style={{ display: 'flex', gap: 12, justifyContent: 'center', marginTop: 22 }}>
            <button
              type="button"
              onClick={() => this.setState({ error: null, resetKey: this.state.resetKey + 1 })}
              style={{
                padding: '11px 22px',
                borderRadius: 999,
                border: '1px solid var(--mp-rose, #a8557a)',
                background: 'var(--mp-rose, #a8557a)',
                color: '#fff',
                cursor: 'pointer',
                font: 'inherit',
              }}
            >
              Try again
            </button>
            <Link
              to="/"
              style={{
                padding: '11px 22px',
                borderRadius: 999,
                border: '1px solid currentColor',
                color: 'inherit',
                textDecoration: 'none',
                font: 'inherit',
              }}
            >
              Back to the shop
            </Link>
          </div>
        </div>
      );
    }
    return <div key={this.state.resetKey}>{this.props.children}</div>;
  }
}
