export interface RecommendationItem {
  product_id: string;
  slug: string;
  title: string;
  price: string;
  score: number;
  strategy: string;
  reason: string;
}

export interface ProductCitationItem {
  product_id: string;
  slug: string;
  title: string;
  price: string;
  store_name: string | null;
  reason: string;
}

export interface AssistantChatResponse {
  session_id?: string;
  message: string;
  parsed_budget: string | null;
  intent: string;
  recommendations: RecommendationItem[];
  citations?: ProductCitationItem[];
  follow_up_prompts?: string[];
  comparison_summary?: string | null;
  grounded?: boolean;
}
