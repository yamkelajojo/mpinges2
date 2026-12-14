import { describe, it, expect } from 'vitest';
import { googleMapsUrl, osmUrl } from '../src/lib/maps';

describe('maps URL helpers', () => {
  it('encodes street address in Google Maps URL', () => {
    const url = googleMapsUrl('14 Tyrwhitt Ave, Rosebank, Johannesburg');
    expect(url).toContain('https://www.google.com/maps/search/?api=1&query=');
    expect(url).toContain('14%20Tyrwhitt%20Ave');
  });

  it('formats coordinates for Google Maps and OpenStreetMap', () => {
    const g = googleMapsUrl(null, -26.1456, 28.0419);
    expect(g).toBe('https://www.google.com/maps/search/?api=1&query=-26.145600,28.041900');

    const o = osmUrl(-33.9249, 18.4241, 14);
    expect(o).toBe('https://www.openstreetmap.org/?mlat=-33.924900&mlon=18.424100#map=14/-33.924900/18.424100');
  });
});
