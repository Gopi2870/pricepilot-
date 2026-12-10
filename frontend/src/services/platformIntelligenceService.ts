import { apiRequest } from "@/services/apiClient";
import type {
  BudgetOptimizeRequest,
  BudgetOptimizeResponse,
  CombinedRevenueSummary,
  DLQReplayResponse,
  PipelineHealthResponse,
  RecommendationFeedbackRequest,
  RecommendationFeedResponse,
  UserEntitlements,
} from "@/types/phase21";

export const platformIntelligenceService = {
  getRecommendations(limit = 10, category?: string): Promise<RecommendationFeedResponse> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (category) {
      params.set("category", category);
    }
    return apiRequest<RecommendationFeedResponse>(`/recommendations/feed?${params.toString()}`);
  },

  optimizeBudget(payload: BudgetOptimizeRequest): Promise<BudgetOptimizeResponse> {
    return apiRequest<BudgetOptimizeResponse>("/recommendations/budget-optimize", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  submitRecommendationFeedback(payload: RecommendationFeedbackRequest): Promise<{ recorded: boolean }> {
    return apiRequest<{ recorded: boolean }>("/recommendations/feedback", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getPipelineHealth(): Promise<PipelineHealthResponse> {
    return apiRequest<PipelineHealthResponse>("/pipelines/health");
  },

  replayPipelineDLQ(): Promise<DLQReplayResponse> {
    return apiRequest<DLQReplayResponse>("/pipelines/dlq/replay", {
      method: "POST",
    });
  },

  getCombinedRevenue(): Promise<CombinedRevenueSummary> {
    return apiRequest<CombinedRevenueSummary>("/monetization/revenue");
  },

  getEntitlements(): Promise<UserEntitlements> {
    return apiRequest<UserEntitlements>("/monetization/entitlements");
  },
};
