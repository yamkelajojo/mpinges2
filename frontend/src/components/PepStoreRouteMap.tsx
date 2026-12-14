import { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import {
  Button,
  Card,
  BlockStack,
  Banner,
  Divider,
  InlineStack,
} from '@shopify/polaris';
import {
  MapPin,
  Crosshair,
  Maximize,
  Minimize,
} from 'react-feather';
import { api } from '../lib/api';
import type { PepStore, DeliveryRoute } from '../types';

// MapLibre GL v6 loads its worker from a separate module at runtime, which
// bundlers like Vite cannot resolve on their own. Hand it the bundled URL.
maplibregl.setWorkerUrl(maplibreWorkerUrl);

interface Props {
  store: PepStore | null;
  onRouteReady?: (route: DeliveryRoute) => void;
  className?: string;
}

// Mthwalume, KwaZulu-Natal (HQ)
const DEFAULT_CENTER: [number, number] = [30.6667, -30.4167];

// Primary style is OpenFreeMap. Carto's CDN style is a fallback for networks
// where tile.openfreemap.org is unreachable.
const MAP_STYLES = [
  'https://tile.openfreemap.org/style/bright',
  'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json',
];

const CUSTOMER_MARKER_COLOR = '#2563eb';
const STORE_MARKER_COLOR = '#8F2D56';
const ROUTE_LINE_COLOR = '#DA1884';
const ROUTE_SOURCE_ID = 'mp-route-line';
const ROUTE_MIN_INTERVAL_MS = 10_000;
const ROUTE_MIN_MOVE_M = 100;

const escapeHtml = (value: string): string =>
  value.replace(
    /[&<>"']/g,
    (ch) =>
      ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      })[ch] as string,
  );

function createStoreMarker(store: PepStore): maplibregl.Marker {
  const el = document.createElement('div');
  el.style.cssText = [
    'width:28px',
    'height:28px',
    `background:${STORE_MARKER_COLOR}`,
    'border-radius:50%',
    'border:3px solid #fff',
    'box-shadow:0 2px 6px rgba(0,0,0,0.3)',
    'display:flex',
    'align-items:center',
    'justify-content:center',
    'font-size:16px',
  ].join(';');
  el.textContent = '🏪';
  el.title = store.name;

  const address = [store.line1, store.line2, `${store.city}, ${store.province} ${store.postal}`]
    .filter(Boolean)
    .map((part) => escapeHtml(String(part)))
    .join('<br/>');

  return new maplibregl.Marker({ element: el })
    .setLngLat([store.lng, store.lat])
    .setPopup(
      new maplibregl.Popup({ offset: 20 }).setHTML(
        `<div style="font-family: var(--mp-font-sans); font-size: 0.85rem;">` +
          `<strong style="color:${STORE_MARKER_COLOR}">${escapeHtml(store.name)}</strong><br/>` +
          `${address}<br/><small>${escapeHtml(store.phone)}</small></div>`,
      ),
    );
}

function createCustomerMarker(
  lat: number,
  lng: number,
): maplibregl.Marker {
  const el = document.createElement('div');
  el.style.cssText = [
    'width:20px',
    'height:20px',
    `background:${CUSTOMER_MARKER_COLOR}`,
    'border-radius:50%',
    'border:3px solid #fff',
    'box-shadow:0 0 8px rgba(37,99,235,0.6)',
    'animation:mp-customer-pulse 2s infinite',
  ].join(';');
  el.title = 'Your location';
  return new maplibregl.Marker({ element: el }).setLngLat([lng, lat]);
}

async function loadMapStyle(): Promise<string | maplibregl.StyleSpecification> {
  for (const url of MAP_STYLES) {
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
      if (!res.ok) continue;
      return (await res.json()) as maplibregl.StyleSpecification;
    } catch {
      // Host unreachable or malformed style JSON - try the next style.
    }
  }
  return MAP_STYLES[0];
}

function distanceMeters(
  aLat: number,
  aLng: number,
  bLat: number,
  bLng: number,
): number {
  const dLat = (bLat - aLat) * 111_320;
  const dLng = (bLng - aLng) * 111_320 * Math.cos((aLat * Math.PI) / 180);
  return Math.hypot(dLat, dLng);
}

function add3dBuildings(map: maplibregl.Map) {
  const style = map.getStyle();
  const sourceId = Object.keys(style.sources || {}).find(
    (id) => style.sources[id].type === 'vector',
  );
  if (!sourceId) return;
  try {
    map.addLayer({
      id: 'mp-buildings-3d',
      source: sourceId,
      'source-layer': 'building',
      type: 'fill-extrusion',
      minzoom: 14,
      paint: {
        'fill-extrusion-color': '#d9d2c7',
        'fill-extrusion-height': [
          'coalesce',
          ['get', 'render_height'],
          ['get', 'height'],
          0,
        ],
        'fill-extrusion-base': [
          'coalesce',
          ['get', 'render_min_height'],
          ['get', 'min_height'],
          0,
        ],
        'fill-extrusion-opacity': 0.6,
      },
    });
  } catch {
    // Style has no usable building layer - skip the 3D extrusion.
  }
}

export function PepStoreRouteMap({
  store,
  onRouteReady,
  className,
}: Props) {
  const mapRef = useRef<maplibregl.Map | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const customerMarkerRef = useRef<maplibregl.Marker | null>(null);
  const storeMarkerRef = useRef<maplibregl.Marker | null>(null);
  const lastRouteRequestRef = useRef<{
    at: number;
    lat: number;
    lng: number;
    storeId: string;
  } | null>(null);

  const [fullscreen, setFullscreen] = useState(false);
  const [mapReady, setMapReady] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [route, setRoute] = useState<DeliveryRoute | null>(null);
  const [customerCoords, setCustomerCoords] = useState<
    [number, number] | null
  >(null);
  const [tracking, setTracking] = useState(false);

  // --- Initialize map once ---
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let cancelled = false;
    let map: maplibregl.Map | null = null;

    loadMapStyle().then((style) => {
      if (cancelled) return;
      map = new maplibregl.Map({
        container,
        style,
        center: DEFAULT_CENTER,
        zoom: 15,
        pitch: 45,
        bearing: 0,
      });
      mapRef.current = map;
      map.on('style.load', () => {
        if (map) add3dBuildings(map);
      });
      setMapReady(true);
    });

    return () => {
      cancelled = true;
      map?.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, []);

  // --- Store marker + camera ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !store) return;

    storeMarkerRef.current?.remove();
    storeMarkerRef.current = createStoreMarker(store).addTo(map);

    map.flyTo({
      center: [store.lng, store.lat],
      zoom: 14,
      pitch: 45,
      bearing: 0,
      duration: 1200,
    });

    return () => {
      storeMarkerRef.current?.remove();
      storeMarkerRef.current = null;
    };
  }, [store, mapReady]);

  // --- Customer marker ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !customerCoords) return;
    const [lat, lng] = customerCoords;
    if (customerMarkerRef.current) {
      customerMarkerRef.current.setLngLat([lng, lat]);
    } else {
      customerMarkerRef.current = createCustomerMarker(lat, lng).addTo(map);
    }
  }, [customerCoords, mapReady]);

  // --- Recalculate the route on movement (throttled) ---
  useEffect(() => {
    if (!customerCoords || !store) return;
    const [lat, lng] = customerCoords;
    const last = lastRouteRequestRef.current;
    if (
      last &&
      last.storeId === store.id &&
      Date.now() - last.at < ROUTE_MIN_INTERVAL_MS &&
      distanceMeters(last.lat, last.lng, lat, lng) < ROUTE_MIN_MOVE_M
    ) {
      return;
    }
    lastRouteRequestRef.current = {
      at: Date.now(),
      lat,
      lng,
      storeId: store.id,
    };
    void loadRoute(lat, lng, store);
  }, [customerCoords, store]);

  async function loadRoute(
    customerLat: number,
    customerLng: number,
    target: PepStore,
  ) {
    setLoading(true);
    setError(null);
    setRoute(null);
    try {
      const res = await api.get<{
        source: string;
        distance_km: number;
        coords: [number, number][];
      }>(
        `/delivery/route?customer_lat=${customerLat}&customer_lng=${customerLng}&store_lat=${target.lat}&store_lng=${target.lng}`,
      );
      const routeData: DeliveryRoute = {
        source: res.source,
        distance_km: res.distance_km,
        coords: res.coords,
      };
      setRoute(routeData);
      onRouteReady?.(routeData);
    } catch {
      setError('Could not calculate route to store.');
    } finally {
      setLoading(false);
    }
  }

  // --- Draw the route line ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !route || route.coords.length === 0) return;

    if (map.getLayer(ROUTE_SOURCE_ID)) map.removeLayer(ROUTE_SOURCE_ID);
    if (map.getSource(ROUTE_SOURCE_ID)) map.removeSource(ROUTE_SOURCE_ID);

    map.addSource(ROUTE_SOURCE_ID, {
      type: 'geojson',
      data: {
        type: 'Feature',
        properties: {},
        geometry: {
          type: 'LineString',
          coordinates: route.coords.map(([lat, lng]) => [lng, lat]),
        },
      },
    });
    map.addLayer({
      id: ROUTE_SOURCE_ID,
      type: 'line',
      source: ROUTE_SOURCE_ID,
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: {
        'line-color': ROUTE_LINE_COLOR,
        'line-width': 4,
        'line-opacity': 0.8,
      },
    });

    const bounds = new maplibregl.LngLatBounds();
    for (const [lat, lng] of route.coords) bounds.extend([lng, lat]);
    map.fitBounds(bounds, { padding: 60, duration: 1000, maxZoom: 16 });

    return () => {
      if (map.getLayer(ROUTE_SOURCE_ID)) map.removeLayer(ROUTE_SOURCE_ID);
      if (map.getSource(ROUTE_SOURCE_ID)) map.removeSource(ROUTE_SOURCE_ID);
    };
  }, [route, mapReady]);

  // --- GPS watch ---
  useEffect(() => {
    if (!tracking || !navigator.geolocation) return;

    const id = navigator.geolocation.watchPosition(
      (pos) => {
        setCustomerCoords([
          pos.coords.latitude,
          pos.coords.longitude,
        ]);
      },
      () => {
        setError('Unable to access your location.');
        setTracking(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 2000 },
    );

    return () => navigator.geolocation.clearWatch(id);
  }, [tracking]);

  function startTracking() {
    if (!navigator.geolocation) {
      setError('Geolocation not supported.');
      return;
    }
    setError(null);
    setTracking(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCustomerCoords([
          pos.coords.latitude,
          pos.coords.longitude,
        ]);
        mapRef.current?.easeTo({
          center: [pos.coords.longitude, pos.coords.latitude],
          zoom: 16,
          duration: 800,
        });
      },
      () => {
        setTracking(false);
        setError('Location access denied.');
      },
    );
  }

  function stopTracking() {
    setTracking(false);
  }

  // --- Inject pulse animation CSS once ---
  useEffect(() => {
    const style = document.createElement('style');
    style.textContent = `
      @keyframes mp-customer-pulse {
        0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.7); }
        70% { transform: scale(1.4); box-shadow: 0 0 0 12px rgba(37, 99, 235, 0); }
        100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(37, 99, 235, 0); }
      }
    `;
    document.head.appendChild(style);
    return () => {
      document.head.removeChild(style);
    };
  }, []);

  const routeDistance = route?.distance_km;
  const routeSource = route?.source;

  const mapStyle = {
    width: '100%',
    height: fullscreen ? '100vh' : '320px',
    borderRadius: fullscreen ? 0 : 8,
    border: '1px solid var(--mp-border)',
    position: fullscreen ? 'fixed' : 'static',
    top: fullscreen ? 0 : undefined,
    left: fullscreen ? 0 : undefined,
    right: fullscreen ? 0 : undefined,
    bottom: fullscreen ? 0 : undefined,
    zIndex: fullscreen ? 50 : undefined,
  } as React.CSSProperties;

  return (
    <div style={{ width: '100%' }} className={className}>
      <BlockStack gap="300">
        <div style={{ padding: 0, overflow: 'hidden', borderRadius: 8 }}>
          <Card>
            <div
              ref={containerRef}
              style={mapStyle}
              className="mp-route-map"
            />
            {fullscreen && (
              <div className="mp-map-fullscreen-overlay">
                <div style={{ position: 'absolute', top: 12, right: 12, zIndex: 60 }}>
                  <Button
                    size="slim"
                    variant="tertiary"
                    icon={<Minimize size={16} />}
                    onClick={() => setFullscreen(false)}
                    aria-label="Exit fullscreen"
                  />
                </div>
              </div>
            )}
            {!fullscreen && (
              <div className="mp-map-controls">
                <div style={{ position: 'absolute', top: 12, right: 12, zIndex: 60 }}>
                  <Button
                    size="slim"
                    variant="tertiary"
                    icon={<Maximize size={16} />}
                    onClick={() => setFullscreen(true)}
                    aria-label="Fullscreen map"
                  />
                </div>
                {store && (
                  <div style={{ position: 'absolute', bottom: 12, right: 12, zIndex: 60 }}>
                    <Button
                      size="slim"
                      variant={tracking ? 'primary' : 'tertiary'}
                      icon={<Crosshair size={14} />}
                      onClick={() => (tracking ? stopTracking() : startTracking())}
                      aria-label={tracking ? 'Stop GPS tracking' : 'Start GPS navigation'}
                    >
                      {tracking ? 'Navigating' : 'Navigate with GPS'}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>

        {error && <Banner tone="critical">{error}</Banner>}

        {!fullscreen && store && (
          <BlockStack gap="200">
            <Divider />
            <InlineStack align="space-between" blockAlign="center">
              <div>
                <MapPin size={14} color={STORE_MARKER_COLOR} />
                <span style={{ marginLeft: '0.5rem', fontWeight: 600, color: 'var(--mp-ink)' }}>
                  {store.name}
                </span>
              </div>
              {loading && (
                <span style={{ fontSize: '0.85rem', color: 'var(--mp-ink-muted)' }}>
                  Calculating route…
                </span>
              )}
              {!loading && routeDistance != null && (
                <span style={{ fontSize: '0.85rem', color: 'var(--mp-ink-muted)' }}>
                  {routeDistance} km · {routeSource === 'osm' ? 'Street route' : 'Direct line'}
                </span>
              )}
            </InlineStack>
            <div style={{ fontSize: '0.78rem', color: 'var(--mp-ink-muted)' }}>
              {store.line1}{store.line2 ? ', ' + store.line2 : ''}{' '}
              {store.city}, {store.province} {store.postal}
            </div>
            <div style={{ fontSize: '0.78rem', color: 'var(--mp-ink-muted)' }}>
              {store.phone} · {store.hours}
            </div>
            {tracking && (
              <div style={{ color: '#16a34a', fontSize: '0.78rem', fontWeight: 500 }}>
                📍 GPS navigation active — following your location
              </div>
            )}
          </BlockStack>
        )}
      </BlockStack>
    </div>
  );
}
