export interface RecommendationItem {
  product_id: string;
  slug: string;
  title: string;
  brand?: string | null;
  category?: string | null;
  price: number;
  score: number;
  explanation: string;
  reasons: string[];
}

export interface RecommendationFeedResponse {
  strategy: string;
  total: number;
  items: RecommendationItem[];
}

export interface BudgetOptimizeRequest {
  budget: number;
  category?: string;
  max_items?: number;
}

export interface BudgetOptimizeResponse {
  budget: number;
  total_cost: number;
  remaining_budget: number;
  utility_score: number;
  selected_items: RecommendationItem[];
}

export interface RecommendationFeedbackRequest {
  product_id: string;
  signal: "view" | "click" | "wishlist" | "dismiss";
}

export interface PipelineHealthProvider {
  provider: string;
  status: "healthy" | "degraded" | "stale";
  staleness_minutes: number | null;
  latest_run_at: string | null;
  pass_rate: number | null;
  dlq_backlog: number;
  breaches: string[];
}

export interface PipelineHealthResponse {
  total_providers: number;
  healthy_count: number;
  degraded_count: number;
  stale_count: number;
  dlq_stats: Record<string, number>;
  providers: PipelineHealthProvider[];
}

export interface DLQReplayResponse {
  attempted: number;
  recovered: number;
  rescheduled: number;
  poisoned: number;
  dlq_stats: Record<string, number>;
}

export interface CombinedRevenueSummary {
  mrr_usd: number;
  arr_usd: number;
  active_subscriptions: number;
  affiliate_clicks: number;
  affiliate_conversions: number;
  affiliate_commission_usd: number;
  conversion_rate: number;
}

export interface UserEntitlements {
  tier: string;
  max_price_alerts: number;
  max_wishlist_items: number;
  ai_assistant_daily_limit: number;
  advanced_forecasting: boolean;
}
