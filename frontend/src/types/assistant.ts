export interface RecommendationItem {
  product_id: string;
  slug: string;
  title: string;
  price: string;
  score: number;
  strategy: string;
  reason: string;
}

export interface AssistantChatResponse {
  message: string;
  parsed_budget: string | null;
  intent: string;
  recommendations: RecommendationItem[];
}
