import 'leaflet/dist/leaflet.css';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import { Button, InlineStack, Text, BlockStack } from '@shopify/polaris';
import { ExternalLink, MapPin } from 'react-feather';
import { googleMapsUrl, osmUrl } from '../lib/maps';

interface Props {
  lat?: number | null;
  lng?: number | null;
  address?: string | null;
  label?: string;
}

export function DeliveryMap({ lat, lng, address, label = 'Delivery Destination' }: Props) {
  const hasCoords = typeof lat === 'number' && typeof lng === 'number';
  const gUrl = googleMapsUrl(address, lat, lng);
  const oUrl = hasCoords ? osmUrl(lat!, lng!) : null;

  return (
    <BlockStack gap="300">
      {hasCoords ? (
        <div className="mp-map-wrap">
          <MapContainer center={[lat!, lng!]} zoom={13} scrollWheelZoom={false}>
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <CircleMarker
              center={[lat!, lng!]}
              radius={10}
              pathOptions={{ color: '#8F2D56', fillColor: '#DA1884', fillOpacity: 0.75, weight: 2 }}
            >
              <Popup>
                <div style={{ fontFamily: 'var(--mp-font-sans)', fontSize: '0.8rem' }}>
                  <strong>{label}</strong>
                  {address && <div style={{ marginTop: 4 }}>{address}</div>}
                </div>
              </Popup>
            </CircleMarker>
          </MapContainer>
        </div>
      ) : (
        <div
          style={{
            padding: '2rem',
            background: 'var(--mp-stone)',
            borderRadius: 4,
            textAlign: 'center',
            color: 'var(--mp-ink-muted)',
          }}
        >
          <MapPin size={22} />
          <Text as="p" variant="bodySm">
            Map coordinates pending — open in Google Maps for turn-by-turn directions.
          </Text>
        </div>
      )}

      {address && (
        <Text as="p" variant="bodySm" tone="subdued">
          {address}
        </Text>
      )}

      <InlineStack gap="200">
        <a href={gUrl} target="_blank" rel="noreferrer">
          <Button size="slim" icon={<ExternalLink size={13} />}>
            Open in Google Maps
          </Button>
        </a>
        {oUrl && (
          <a href={oUrl} target="_blank" rel="noreferrer">
            <Button size="slim" variant="tertiary">
              OpenStreetMap
            </Button>
          </a>
        )}
      </InlineStack>
    </BlockStack>
  );
}
