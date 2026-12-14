import { ChoiceList, BlockStack, Text, InlineStack } from '@shopify/polaris';
import type { ProductVariant } from '../types';

interface Props {
  variants: ProductVariant[];
  selectedId: number | null;
  onSelect: (variant: ProductVariant) => void;
}

export function VariantPicker({ variants, selectedId, onSelect }: Props) {
  const colors = Array.from(
    new Map(variants.map((v) => [v.color_name, v.color_hex || '#B87E84'])).entries(),
  );
  const selected = variants.find((v) => v.id === selectedId) || variants[0];
  const activeColor = selected?.color_name || colors[0]?.[0] || '';

  const colorVariants = variants.filter((v) => v.color_name === activeColor);

  const choices = colorVariants.map((v) => ({
    label: v.stock <= 0 ? `${v.size} — Sold out` : `${v.size}${v.stock <= 3 ? ` (Only ${v.stock} left)` : ''}`,
    value: String(v.id),
    disabled: v.stock <= 0,
  }));

  function handleColorPick(colorName: string) {
    const sameSize = variants.find(
      (v) => v.color_name === colorName && v.size === selected?.size && v.stock > 0,
    );
    const firstInStock = variants.find((v) => v.color_name === colorName && v.stock > 0);
    const anyMatch = variants.find((v) => v.color_name === colorName);
    const target = sameSize || firstInStock || anyMatch;
    if (target) onSelect(target);
  }

  return (
    <BlockStack gap="400">
      <div>
        <Text as="p" variant="bodySm" tone="subdued">
          COLOUR — <span style={{ color: 'var(--mp-ink)', letterSpacing: '0.08em' }}>{activeColor}</span>
        </Text>
        <div style={{ marginTop: '0.6rem' }}>
          <InlineStack gap="300">
            {colors.map(([name, hex]) => (
              <button
                key={name}
                type="button"
                title={name}
                aria-label={`Select colour ${name}`}
                className={`mp-swatch ${activeColor === name ? 'active' : ''}`}
                style={{ backgroundColor: hex, width: 26, height: 26 }}
                onClick={() => handleColorPick(name)}
              />
            ))}
          </InlineStack>
        </div>
      </div>

      <ChoiceList
        title="Select Size"
        choices={choices}
        selected={selected ? [String(selected.id)] : []}
        onChange={(vals) => {
          const found = variants.find((v) => String(v.id) === vals[0]);
          if (found) onSelect(found);
        }}
      />
    </BlockStack>
  );
}
