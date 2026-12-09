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
