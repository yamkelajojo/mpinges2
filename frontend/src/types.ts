export type Role = 'customer' | 'supervisor' | 'seller' | 'developer';

export interface User {
  id: number;
  name: string;
  email: string;
  phone?: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface Address {
  id: number;
  user_id?: number | null;
  label?: string | null;
  recipient_name?: string | null;
  phone?: string | null;
  line1: string;
  line2?: string | null;
  city: string;
  state?: string | null;
  postal: string;
  country: string;
  lat?: number | null;
  lng?: number | null;
  is_default: boolean;
}

export interface PepStore {
  id: string;
  name: string;
  line1: string;
  line2?: string | null;
  city: string;
  province: string;
  postal: string;
  country: string;
  phone: string;
  lat: number;
  lng: number;
  hours: string;
  distance_km?: number;
}

export interface ProductVariant {
  id: number;
  product_id: number;
  sku: string;
  size: string;
  color_name: string;
  color_hex?: string | null;
  price: number;
  stock: number;
  image?: string | null;
}

export interface Product {
  id: number;
  title: string;
  slug: string;
  description?: string | null;
  editorial_note?: string | null;
  care_instructions?: string | null;
  category: 'women' | 'men' | 'kids' | 'unisex' | 'accessories';
  subcategory?: string | null;
  base_price: number;
  images?: string[] | null;
  rating_rate?: number | null;
  rating_count?: number | null;
  material?: string | null;
  brand?: string | null;
  season?: string | null;
  is_featured: boolean;
  status: string;
  variants: ProductVariant[];
}

export interface CartItem {
  id: number;
  product_variant_id: number;
  product_id: number;
  product_title: string;
  product_slug: string;
  sku: string;
  size: string;
  color_name: string;
  color_hex?: string | null;
  image?: string | null;
  unit_price: number;
  quantity: number;
  line_total: number;
  stock: number;
}

export interface Cart {
  id?: number | null;
  items: CartItem[];
  item_count: number;
  subtotal: number;
  shipping: number;
  total: number;
  free_shipping_threshold: number;
  currency: string;
}

export interface DeliveryUpdate {
  status: string;
  at: string;
  note?: string;
  location?: string;
}

export interface Delivery {
  id: number;
  order_id: number;
  adapter: string;
  reference: string;
  status: string;
  status_updates?: DeliveryUpdate[] | null;
  label_url?: string | null;
  estimated_delivery?: string | null;
  tracking_url?: string | null;
}

export interface Payment {
  id: number;
  order_id: number;
  stripe_id?: string | null;
  amount: number;
  refunded_amount: number;
  currency: string;
  status: string;
  method: string;
  paid_at?: string | null;
}

export interface OrderItem {
  id: number;
  product_variant_id?: number | null;
  title_snapshot: string;
  sku_snapshot: string;
  size_snapshot: string;
  color_snapshot: string;
  image_snapshot?: string | null;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface Dispute {
  id: number;
  order_id: number;
  customer_id: number;
  reason: string;
  note?: string | null;
  status: 'open' | 'review' | 'resolved';
  resolution?: 'refund' | 'partial' | 'reject' | null;
  resolution_note?: string | null;
  refund_amount?: number | null;
  created_at: string;
  updated_at: string;
}

export interface Order {
  id: number;
  order_number: string;
  customer_id?: number | null;
  customer_name?: string | null;
  customer_email?: string | null;
  guest_email?: string | null;
  guest_name?: string | null;
  guest_phone?: string | null;
  shipping_snapshot?: {
    recipient_name?: string;
    phone?: string;
    line1?: string;
    line2?: string;
    city?: string;
    state?: string;
    postal?: string;
    country?: string;
    lat?: number;
    lng?: number;
    formatted?: string;
  } | null;
  subtotal: number;
  shipping: number;
  total: number;
  currency: string;
  status: string;
  delivery_adapter: string;
  pep_reference?: string | null;
  notes?: string | null;
  created_at: string;
  items: OrderItem[];
  delivery?: Delivery | null;
  payment?: Payment | null;
  disputes: Dispute[];
  chat_count: number;
  google_maps_url?: string | null;
  osm_url?: string | null;
}

export interface ChatMessage {
  id: number;
  order_id: number;
  sender_id: number;
  sender_name: string;
  sender_role: string;
  body: string;
  encrypted: boolean;
  created_at: string;
}

export interface NotificationItem {
  id: number;
  type: string;
  title: string;
  body: string;
  data?: Record<string, unknown> | null;
  is_read: boolean;
  created_at: string;
}

export interface PaletteColor {
  name: string;
  hex: string;
  usage: number;
  stock: number;
}

export interface ColorMatch {
  name: string;
  hex: string;
  delta_e: number;
  confidence: number;
  source: 'catalog' | 'lexicon';
}

export interface DetectedColor {
  hex: string;
  share: number;
  matches: ColorMatch[];
}

export interface ColorAnalysis {
  method: string;
  background_hex: string;
  is_multicolor: boolean;
  palette_size: number;
  suggested?: ColorMatch | null;
  dominant: DetectedColor[];
}

export interface UploadResult {
  url: string;
  filename: string;
  size: number;
  content_type: string;
}

export interface DashboardAggregates {
  orders_by_status: { status: string; count: number }[];
  catalog_by_category: { category: string; count: number }[];
  color_palette: { name: string; hex: string; variants: number; stock: number }[];
  low_stock_items: {
    variant_id: number;
    title: string;
    sku: string;
    size: string;
    color: string;
    hex: string;
    stock: number;
  }[];
  revenue_by_month?: { month: string; revenue: number }[];
}

export interface DeliveryRoute {
  source: string;
  distance_km: number;
  coords: [number, number][];
}

export interface PepStoreRoute {
  store: PepStore;
  route: DeliveryRoute | null;
  loading: boolean;
  error: string | null;
}

/** A page of products from GET /products. */
export interface ProductListOut {
  items: Product[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
