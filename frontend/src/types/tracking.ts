export interface PriceAlert {
  id: string;
  variant_id: string;
  product_title: string;
  product_slug: string;
  variant_title: string;
  target_price: string;
  current_best_price: string | null;
  currency: string;
  is_active: boolean;
  notify_email: boolean;
  notify_push: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

export interface CreatePriceAlertPayload {
  variant_id: string;
  target_price: string;
  currency?: string;
  notify_email?: boolean;
  notify_push?: boolean;
}

export interface WishlistItem {
  id: string;
  variant_id: string;
  product_title: string;
  product_slug: string;
  variant_title: string;
  current_best_price: string | null;
  notes: string | null;
  created_at: string;
}

export interface Wishlist {
  id: string;
  name: string;
  is_default: boolean;
  items: WishlistItem[];
}

export interface NotificationItem {
  id: string;
  channel: string;
  notification_type: string;
  title: string;
  body: string;
  action_url: string | null;
  is_read: boolean;
  sent_at: string | null;
  created_at: string;
}

export interface AlertEvaluationSummary {
  evaluated: number;
  triggered: number;
}
