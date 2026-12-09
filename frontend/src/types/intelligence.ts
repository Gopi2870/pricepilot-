export interface DiscountAssessment {
  genuine_score: number;
  is_genuine_deal: boolean;
  suspicious_list_inflation: boolean;
  savings_vs_median: string;
  verdict: string;
}

export interface PriceForecast {
  product_id: string;
  product_slug: string;
  product_title: string;
  current_best_price: string | null;
  horizon_days: number;
  predicted_price: string;
  lower_bound: string;
  upper_bound: string;
  confidence_score: number;
  recommendation_action: "buy_now" | "wait" | "neutral" | string;
  explanation: string;
  algorithm: string;
  predicted_for_date: string;
  discount_assessment: DiscountAssessment;
}

export interface RankedDeal {
  product_id: string;
  product_slug: string;
  product_title: string;
  brand_name: string | null;
  category_name: string | null;
  current_best_price: string;
  original_price: string | null;
  genuine_score: number;
  is_genuine_deal: boolean;
  suspicious_list_inflation: boolean;
  savings_vs_median: string;
  verdict: string;
  is_simulated: boolean;
}

export interface ValueScore {
  overall_score: number;
  price_competitiveness: number;
  historical_low_proximity: number;
  store_trust_component: number;
  review_component: number;
  tier: string;
  explanation: string;
}

export interface PriceTrend {
  direction: string;
  ma_7d: string | null;
  ma_30d: string | null;
  ma_90d: string | null;
  volatility_percent: number;
  slope_per_observation: number;
  support_low: string | null;
  resistance_high: string | null;
  summary: string;
}

export interface ProductInsights {
  product_slug: string;
  canonical_title: string;
  model_numbers: string[];
  extracted_specs: Record<string, unknown>;
  value_score: ValueScore | null;
  trend: PriceTrend;
}

export interface ForecastDataQuality {
  raw_count: number;
  clean_count: number;
  missing_days_filled: number;
  outliers_clipped: number;
  coverage_ratio: number;
  is_sufficient_for_ml: boolean;
  warnings: string[];
}

export interface AdvancedForecast {
  product_id: string;
  product_slug: string;
  product_title: string;
  horizon_days: number;
  predicted_price: string;
  lower_bound: string;
  upper_bound: string;
  confidence_score: number;
  recommendation_action: string;
  explanation: string;
  algorithm: string;
  model_version: string;
  daily_trajectory: number[];
  data_quality: ForecastDataQuality;
  seasonal_strength: number;
  feature_importances: Record<string, number>;
}
