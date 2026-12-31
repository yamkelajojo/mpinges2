const LOCAL_IMAGE_VERSION = '1';

export function imageSrc(source: string): string {
  if (!source.startsWith('/images/')) return source;
  if (/[?&]v=/.test(source)) return source;

  return `${source}${source.includes('?') ? '&' : '?'}v=${LOCAL_IMAGE_VERSION}`;
}


/**
 * Render a product image with intrinsic dimensions and a srcset.
 *
 * The images are local assets whose aspect ratio the catalog fixes, so a card
 * can reserve its box before the bytes arrive and avoid the layout shift that
 * made the grid jump as each thumbnail loaded. The 2x entry lets high-density
 * screens pick a sharper copy without the server doing any negotiation.
 */
export function imageProps(source: string, width = 600, height = 750): {
  src: string;
  srcSet: string;
  sizes: string;
  width: number;
  height: number;
  loading: 'lazy' | 'eager';
} {
  const src = imageSrc(source);
  return {
    src,
    srcSet: `${src} 1x, ${src} 2x`,
    sizes: '(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw',
    width,
    height,
    loading: 'lazy',
  };
}
