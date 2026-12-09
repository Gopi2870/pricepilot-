export interface Brand {
  id: string;
  name: string;
  slug: string;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description: string | null;
}

export interface StoreOffer {
  mapping_id: string;
  store_name: string;
  store_slug: string;
  seller_name: string;
  seller_is_official: boolean;
  currency: string;
  price: string;
  original_price: string | null;
  shipping_cost: string;
  total_price: string;
  discount_percent: number | null;
  in_stock: boolean;
  stock_label: string | null;
  product_url: string;
  observed_at: string;
  is_simulated: boolean;
}

export interface PriceHistoryPoint {
  observed_at: string;
  price: string;
  shipping_cost: string;
  store_name: string;
}

export interface Variant {
  id: string;
  sku: string;
  title: string;
  attributes: Record<string, unknown>;
  msrp: string | null;
  offers: StoreOffer[];
}

export interface ProductSummary {
  id: string;
  title: string;
  slug: string;
  brand_name: string | null;
  category_name: string | null;
  lowest_price: string | null;
  highest_original_price: string | null;
  discount_percent: number | null;
  store_count: number;
  in_stock: boolean;
  is_simulated: boolean;
}

export interface ProductDetail {
  id: string;
  title: string;
  slug: string;
  description: string | null;
  image_url: string | null;
  specs: Record<string, unknown>;
  brand: Brand | null;
  category: Category | null;
  lowest_current_price: string | null;
  historical_lowest_price: string | null;
  historical_average_price: string | null;
  is_simulated: boolean;
  variants: Variant[];
  price_history: PriceHistoryPoint[];
  similar_products: ProductSummary[];
}

export interface ProductSearchResponse {
  items: ProductSummary[];
  total: number;
  page: number;
  page_size: number;
  brands: Brand[];
  categories: Category[];
}

export interface ProductCompareResponse {
  products: ProductDetail[];
}
