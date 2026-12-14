import { describe, expect, it } from 'vitest';
import { imageSrc } from '../src/lib/images';

describe('storefront image URLs', () => {
  it('versions local images while preserving other sources', () => {
    expect(imageSrc('/images/product.jpg')).toBe('/images/product.jpg?v=1');
    expect(imageSrc('/images/product.jpg?size=small')).toBe('/images/product.jpg?size=small&v=1');
    expect(imageSrc('https://example.com/product.jpg')).toBe('https://example.com/product.jpg');
  });

  it('does not add a duplicate version parameter', () => {
    expect(imageSrc('/images/product.jpg?v=1')).toBe('/images/product.jpg?v=1');
  });
});
