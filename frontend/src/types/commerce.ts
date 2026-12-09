export interface PlanInfo {
  tier: string;
  name: string;
  monthly_price: string;
  alert_limit: number | null;
  features: string[];
}

export interface Subscription {
  id: string;
  plan_tier: string;
  status: string;
  current_period_start: string | null;
  current_period_end: string | null;
}

export interface CheckoutResponse {
  subscription: Subscription;
  amount_charged: string;
  currency: string;
  message: string;
}

export interface AffiliateAnalytics {
  total_clicks: number;
  total_conversions: number;
  conversion_rate_percent: number;
  total_order_value: string;
  total_commission: string;
}
