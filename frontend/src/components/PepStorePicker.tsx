import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import {
  Card,
  Button,
  BlockStack,
  Text,
  Divider,
  Banner,
  InlineStack,
} from '@shopify/polaris';
import { MapPin, Crosshair, Maximize, Minimize, X } from 'react-feather';
import { api, errorMessage } from '../lib/api';
// maplibre is ~500 kB; it is only wanted once a store has been picked, so it is
// loaded on demand rather than in the checkout bundle.
const PepStoreRouteMap = lazy(() =>
  import('./PepStoreRouteMap').then((m) => ({ default: m.PepStoreRouteMap })),
);
import type { PepStore, DeliveryRoute } from '../types';

interface Props {
  onSelect: (store: PepStore) => void;
  selectedId: string | null;
}

export function PepStorePicker({ onSelect, selectedId }: Props) {
  const [stores, setStores] = useState<PepStore[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<PepStore | null>(null);
  const [route, setRoute] = useState<DeliveryRoute | null>(null);
  const listRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (selectedId) {
      const found = stores.find((s) => s.id === selectedId);
      if (found) setSelected(found);
    }
  }, [stores, selectedId]);

  useEffect(() => {
    if (!loading && stores.length > 0 && !selectedId) {
      setSelected(stores[0]);
      onSelect(stores[0]);
    }
  }, [stores, loading, selectedId]);

  async function loadStores(lat: number, lng: number) {
    setLoading(true);
    setError(null);
    setRoute(null);
    try {
      const res = await api.get<{
        stores: PepStore[];
        count: number;
      }>(`/delivery/stores?lat=${lat}&lng=${lng}&radius=100&limit=12`);
      setStores(res.stores);
    } catch (err) {
      setError(errorMessage(err, 'Could not load nearby PEP PAXI stores.'));
      try {
        const res = await api.get<{ stores: PepStore[] }>('/delivery/stores');
        setStores(res.stores);
      } catch {
        // ignore
      }
    } finally {
      setLoading(false);
    }
  }

  function useCurrentLocation() {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.');
      return;
    }
    setLoading(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        loadStores(pos.coords.latitude, pos.coords.longitude);
      },
      (err) => {
        setLoading(false);
        setError(
          err.code === err.PERMISSION_DENIED
            ? 'Location access was denied. You can still browse all PEP PAXI stores.'
            : 'Unable to determine your location.',
        );
        loadStores(-30.4167, 30.6667); // default to Mthwalume HQ
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  }

  useEffect(() => {
    loadStores(-30.4167, 30.6667); // default: Mthwalume, KwaZulu-Natal (HQ)
  }, []);

  const selectedStore = selected || stores[0] || null;

  return (
    <BlockStack gap="300">
      <InlineStack align="space-between" blockAlign="center">
        <Text as="h2" variant="headingMd">
          <MapPin size={16} /> Collect from a PEP PAXI store
        </Text>
        {selectedStore && (
          <Button
            size="slim"
            variant="tertiary"
            tone="critical"
            icon={<X size={13} />}
            onClick={() => {
              listRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }}
          >
            Change store
          </Button>
        )}
      </InlineStack>

      {error && <Banner tone="critical">{error}</Banner>}

      <Card>
        <BlockStack gap="300">
          <InlineStack gap="200" blockAlign="center">
            <Button
              size="slim"
              variant="tertiary"
              icon={<Crosshair size={14} />}
              loading={loading}
              onClick={useCurrentLocation}
              disabled={loading}
            >
              Use my current location
            </Button>
          </InlineStack>

          {selectedStore ? (
            <Suspense
              fallback={
                <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--mp-ink-muted)' }}>
                  Loading the map…
                </div>
              }
            >
              <PepStoreRouteMap
                store={selectedStore}
                onRouteReady={(r) => setRoute(r)}
              />
            </Suspense>
          ) : (
            <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--mp-ink-muted)' }}>
              Select a store to see the route on the 3D map.
            </div>
          )}

          <Divider />

          <Text as="p" variant="bodySm" tone="subdued">
            Closest PEP PAXI collection points{selectedStore ? ' — route shown on map' : ''}
          </Text>

          <div ref={listRef} style={{ maxHeight: 300, overflowY: 'auto' }}>
            {loading ? (
              <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--mp-ink-muted)' }}>
                Loading stores…
              </div>
            ) : (
              stores.map((store) => {
                const isSelected = selectedStore?.id === store.id;
                return (
                  <button
                    key={store.id}
                    type="button"
                    onClick={() => {
                      setSelected(store);
                      setRoute(null);
                      onSelect(store);
                    }}
                    className={`mp-pep-store-item${isSelected ? ' is-selected' : ''}`}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '1rem',
                      padding: '0.85rem 1rem',
                      border: `1px solid ${isSelected ? 'var(--mp-rose)' : 'var(--mp-border)'}`,
                      borderRadius: 6,
                      background: isSelected ? 'var(--mp-blush-soft)' : 'var(--mp-surface)',
                      cursor: 'pointer',
                      width: '100%',
                      textAlign: 'left',
                      marginBottom: '0.5rem',
                    }}
                  >
                    <MapPin size={14} color={isSelected ? 'var(--mp-rose)' : 'var(--mp-ink-muted)'} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, color: 'var(--mp-ink)' }}>{store.name}</div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--mp-ink-muted)', marginTop: 2 }}>
                        {store.line1}{store.line2 ? `, ${store.line2}` : ''}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: 'var(--mp-ink-muted)' }}>
                        {store.city}, {store.province} {store.postal}
                      </div>
                      {store.distance_km != null && (
                        <div style={{ fontSize: '0.75rem', color: 'var(--mp-ink-muted)', marginTop: 2 }}>
                          {store.distance_km} km away · {store.phone}
                        </div>
                      )}
                      <div style={{ fontSize: '0.72rem', color: 'var(--mp-ink-muted)', marginTop: 2 }}>
                        {store.hours}
                      </div>
                    </div>
                  </button>
                );
              })
            )}
          </div>

          {selectedStore && (
            <div style={{ background: 'var(--mp-blush-soft)', border: '1px solid var(--mp-rose)', borderRadius: 6, padding: '1rem' }}>
              <BlockStack gap="200">
                <InlineStack gap="200" blockAlign="center">
                  <MapPin size={14} color="var(--mp-rose)" />
                  <span style={{ color: 'var(--mp-ink)', fontSize: '0.85rem' }}>
                    Selected: <strong>{selectedStore.name}</strong>
                  </span>
                </InlineStack>
                <span style={{ color: 'var(--mp-ink-muted)', fontSize: '0.78rem' }}>
                  {selectedStore.line1}{selectedStore.line2 ? ', ' + selectedStore.line2 : ''},{' '}
                  {selectedStore.city}, {selectedStore.province} {selectedStore.postal}
                </span>
                <span style={{ color: 'var(--mp-ink-muted)', fontSize: '0.78rem' }}>
                  {selectedStore.phone} · {selectedStore.hours}
                </span>
                {route && (
                  <span style={{ color: 'var(--mp-ink-muted)', fontSize: '0.78rem' }}>
                    🗺️ Route: {route.distance_km} km ({route.source === 'osm' ? 'street route' : 'direct line'})
                  </span>
                )}
                <span style={{ color: 'var(--mp-ink-muted)', fontSize: '0.78rem' }}>
                  Your clothes will be delivered to this PEP PAXI point for collection.
                </span>
              </BlockStack>
            </div>
          )}
        </BlockStack>
      </Card>
    </BlockStack>
  );
}
