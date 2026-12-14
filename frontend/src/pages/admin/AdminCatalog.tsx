import { useEffect, useRef, useState } from 'react';
import {
  Card,
  Badge,
  Button,
  BlockStack,
  InlineStack,
  Modal,
  TextField,
  Select,
  FormLayout,
  Thumbnail,
  Banner,
  ProgressBar,
} from '@shopify/polaris';
import { Plus, Archive, UploadCloud, Star } from 'react-feather';
import { api, errorMessage } from '../../lib/api';
import { formatZAR } from '../../lib/format';
import { imageSrc } from '../../lib/images';
import { useCartStore } from '../../store/cart';
import type { ColorAnalysis, Product, UploadResult } from '../../types';

export function AdminCatalogPage() {
  const showToast = useCartStore((s) => s.showToast);
  const [products, setProducts] = useState<Product[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState('women');
  const [price, setPrice] = useState('1950');
  const [material, setMaterial] = useState('100% mulberry silk');
  const [description, setDescription] = useState('');
  const [sku, setSku] = useState('');
  const [size, setSize] = useState('M');
  const [colorName, setColorName] = useState('Dusty Rose');
  const [colorHex, setColorHex] = useState('#B87E84');
  const [stock, setStock] = useState('8');
  const [imageUrl, setImageUrl] = useState('');
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState<ColorAnalysis | null>(null);
  const [uploadError, setUploadError] = useState('');
  const [actionError, setActionError] = useState('');
  const [loading, setLoading] = useState(true);
  const fileRef = useRef<HTMLInputElement>(null);

  async function load() {
    setLoading(true);
    try {
      setProducts(await api.get<Product[]>('/admin/catalog'));
      setActionError('');
    } catch (err) {
      setActionError(errorMessage(err, 'Could not load the catalog.'));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleImage(file: File) {
    setUploading(true);
    setUploadError('');
    setAnalysis(null);
    try {
      const [upload, colors] = await Promise.all([
        api.upload<UploadResult>('/admin/uploads', file),
        api.upload<ColorAnalysis>('/admin/colors/analyze', file),
      ]);
      setImageUrl(upload.url);
      setAnalysis(colors);
      const top = colors.suggested;
      if (top) {
        setColorName(top.name);
        setColorHex(top.hex);
      }
    } catch (err) {
      setUploadError(errorMessage(err, 'Could not process that image.'));
    } finally {
      setUploading(false);
      setAnalyzing(false);
    }
  }

  async function handleCreate() {
    setActionError('');
    try {
      await api.post('/admin/catalog', {
        title,
        category,
        base_price: Number(price),
        material,
        description,
        images: [imageUrl || '/images/prod-silk-dress.jpg'],
        variants: [
          {
            sku: sku || `MP-${Date.now().toString().slice(-5)}`,
            size,
            color_name: colorName,
            color_hex: colorHex,
            price: Number(price),
            stock: Number(stock),
          },
          ],      });
      setCreateOpen(false);
      setTitle('');
      setDescription('');
      setSku('');
      setImageUrl('');
      setAnalysis(null);
      showToast('New piece published to catalog');
      await load();
    } catch (err) {
      setActionError(errorMessage(err, 'Could not create the product.'));
    }
  }

  async function archive(id: number) {
    setActionError('');
    try {
      await api.delete(`/admin/catalog/${id}`);
      showToast('Product archived');
      await load();
    } catch (err) {
      setActionError(errorMessage(err, 'Could not archive the product.'));
    }
  }

  return (
    <BlockStack gap="400">
      <InlineStack align="space-between" blockAlign="end">
        <div>
          <div className="mp-eyebrow">Merchandising</div>
          <h1 className="mp-section-title" style={{ fontSize: '2.2rem' }}>Catalog ({products.length})</h1>
        </div>
        <Button variant="primary" icon={<Plus size={14} />} onClick={() => setCreateOpen(true)}>
          Add Piece
        </Button>
      </InlineStack>

      {actionError && (
        <Banner tone="critical" onDismiss={() => setActionError('')}>
          <p>{actionError}</p>
        </Banner>
      )}

      <Card>
        <div className="mp-table-wrap">
          <table className="mp-table">
            <thead>
              <tr>
                <th>Piece</th>
                <th>Category</th>
                <th>Price</th>
                <th>Variants / Stock</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {products.map((p) => {
                const totalStock = p.variants.reduce((a, v) => a + v.stock, 0);
                return (
                  <tr key={p.id}>
                    <td>
                      <InlineStack gap="200" blockAlign="center" wrap={false}>
                        <Thumbnail source={imageSrc(p.images?.[0] || '/images/prod-silk-dress.jpg')} alt={p.title} size="small" />
                        <div>
                          <div>{p.title}</div>
                          <div style={{ fontSize: '0.72rem', color: 'var(--mp-ink-muted)' }}>{p.brand}</div>
                        </div>
                      </InlineStack>
                    </td>
                    <td style={{ textTransform: 'capitalize' }}>{p.category}</td>
                    <td>{formatZAR(p.base_price)}</td>
                    <td>
                      {p.variants.length} SKUs · {totalStock} units
                    </td>
                    <td>
                      <Badge tone={p.status === 'active' ? 'success' : 'warning'}>{p.status}</Badge>
                    </td>
                    <td>
                      {p.status === 'active' && (
                        <Button size="slim" variant="tertiary" icon={<Archive size={13} />} onClick={() => archive(p.id)}>
                          Archive
                        </Button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Publish New Atelier Piece"
        primaryAction={{ content: 'Publish', onAction: handleCreate, disabled: !title.trim() || uploading }}
        secondaryActions={[{ content: 'Cancel', onAction: () => setCreateOpen(false) }]}
      >
        <Modal.Section>
          <FormLayout>
            <div>
              <div className="mp-eyebrow" style={{ marginBottom: '0.5rem' }}>Listing image</div>
              <InlineStack gap="300" blockAlign="center">
                {imageUrl ? (
                  <Thumbnail source={imageUrl} alt="Uploaded listing" size="large" />
                ) : (
                  <div className="mp-upload-placeholder">
                    <UploadCloud size={20} />
                  </div>
                )}
                <BlockStack gap="100">
                  <Button onClick={() => fileRef.current?.click()} loading={uploading} icon={<UploadCloud size={14} />}>
                    {imageUrl ? 'Replace image' : 'Upload image'}
                  </Button>
                  <span style={{ fontSize: '0.72rem', color: 'var(--mp-ink-muted)' }}>
                    JPEG, PNG, WebP or GIF · colours detected automatically
                  </span>
                </BlockStack>
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/gif"
                  hidden
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      setAnalyzing(true);
                      handleImage(file);
                    }
                    e.target.value = '';
                  }}
                />
              </InlineStack>
              {(uploading || analyzing) && (
                <div style={{ marginTop: '0.75rem' }}>
                  <ProgressBar size="small" />
                </div>
              )}
              {uploadError && (
                <Banner tone="critical" title="Upload failed">
                  <p>{uploadError}</p>
                </Banner>
              )}
              {analysis && (
                <div className="mp-color-readout">
                  <InlineStack gap="200" blockAlign="center">
                    <Star size={14} />
                    <span className="mp-eyebrow" style={{ margin: 0 }}>
                      Detected palette{analysis.is_multicolor ? ' · multicolour' : ''}
                    </span>
                  </InlineStack>
                  <div className="mp-swatches" style={{ marginTop: '0.5rem' }}>
                    {analysis.dominant.map((c) => (
                      <button
                        key={c.hex}
                        type="button"
                        className="mp-swatch"
                        title={`${c.hex} · ${Math.round(c.share * 100)}%${c.matches[0] ? ` · closest: ${c.matches[0].name}` : ''}`}
                        style={{ background: c.hex, width: 26, height: 26 }}
                        onClick={() => {
                          if (c.matches[0]) {
                            setColorName(c.matches[0].name);
                            setColorHex(c.matches[0].hex);
                          } else {
                            setColorHex(c.hex);
                          }
                        }}
                      />
                    ))}
                  </div>
                  {analysis.suggested && (
                    <p style={{ fontSize: '0.78rem', color: 'var(--mp-ink-soft)', marginTop: '0.5rem' }}>
                      Closest catalog colourway: <strong>{analysis.suggested.name}</strong> ·{' '}
                      {Math.round(analysis.suggested.confidence * 100)}% confidence
                    </p>
                  )}
                </div>
              )}
            </div>

            <TextField label="Title" value={title} onChange={setTitle} autoComplete="off" />
            <FormLayout.Group>
              <Select
                label="Category"
                value={category}
                onChange={setCategory}
                options={['women', 'men', 'unisex', 'kids', 'accessories'].map((c) => ({ label: c, value: c }))}
              />
              <TextField label="Base price (ZAR)" type="number" value={price} onChange={setPrice} autoComplete="off" />
            </FormLayout.Group>
            <TextField label="Material" value={material} onChange={setMaterial} autoComplete="off" />
            <TextField label="Description" value={description} onChange={setDescription} multiline={2} autoComplete="off" />
            <FormLayout.Group>
              <TextField label="Initial SKU" value={sku} onChange={setSku} placeholder="MP-NEW-01" autoComplete="off" />
              <Select label="Size" value={size} onChange={setSize} options={['XS', 'S', 'M', 'L', 'XL', 'XXL', 'OS']} />
              <TextField label="Stock" type="number" value={stock} onChange={setStock} autoComplete="off" />
            </FormLayout.Group>
            <FormLayout.Group>
              <TextField label="Colour name" value={colorName} onChange={setColorName} autoComplete="off" />
              <TextField label="Colour hex" value={colorHex} onChange={setColorHex} autoComplete="off" prefix={<span className="mp-swatch" style={{ background: colorHex }} />} />
            </FormLayout.Group>
          </FormLayout>
        </Modal.Section>
      </Modal>
    </BlockStack>
  );
}
