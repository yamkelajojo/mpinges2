const LOCAL_IMAGE_VERSION = '1';

export function imageSrc(source: string): string {
  if (!source.startsWith('/images/')) return source;
  if (/[?&]v=/.test(source)) return source;

  return `${source}${source.includes('?') ? '&' : '?'}v=${LOCAL_IMAGE_VERSION}`;
}
