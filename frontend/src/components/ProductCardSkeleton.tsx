interface GridProps {
  count?: number;
}

export function ProductCardSkeleton() {
  return (
    <div className="mp-skel-card" aria-hidden="true">
      <div className="mp-skeleton mp-skel-media" />
      <div className="mp-skeleton mp-skel-line mp-skel-line--sm" />
      <div className="mp-skeleton mp-skel-line mp-skel-line--lg" />
      <div className="mp-skeleton mp-skel-line mp-skel-line--md" />
    </div>
  );
}

export function ProductGridSkeleton({ count = 4 }: GridProps) {
  return (
    <div className="mp-product-grid" aria-busy="true" aria-label="Loading pieces">
      {Array.from({ length: count }, (_, i) => (
        <ProductCardSkeleton key={i} />
      ))}
    </div>
  );
}
