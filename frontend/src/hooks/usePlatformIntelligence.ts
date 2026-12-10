import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { platformIntelligenceService } from "@/services/platformIntelligenceService";
import type {
  BudgetOptimizeRequest,
  RecommendationFeedbackRequest,
} from "@/types/phase21";

export function useRecommendationsFeed(limit = 10, category?: string) {
  return useQuery({
    queryKey: ["recommendations", "feed", limit, category ?? "all"],
    queryFn: () => platformIntelligenceService.getRecommendations(limit, category),
  });
}

export function useBudgetOptimizer() {
  return useMutation({
    mutationFn: (payload: BudgetOptimizeRequest) =>
      platformIntelligenceService.optimizeBudget(payload),
  });
}

export function useRecommendationFeedback() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RecommendationFeedbackRequest) =>
      platformIntelligenceService.submitRecommendationFeedback(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["recommendations"] });
    },
  });
}

export function usePipelineHealth() {
  return useQuery({
    queryKey: ["admin", "pipelines", "health"],
    queryFn: () => platformIntelligenceService.getPipelineHealth(),
  });
}

export function useReplayPipelineDLQ() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => platformIntelligenceService.replayPipelineDLQ(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin", "pipelines", "health"] });
    },
  });
}

export function useCombinedRevenue() {
  return useQuery({
    queryKey: ["admin", "monetization", "revenue"],
    queryFn: () => platformIntelligenceService.getCombinedRevenue(),
  });
}

export function useUserEntitlements() {
  return useQuery({
    queryKey: ["monetization", "entitlements"],
    queryFn: () => platformIntelligenceService.getEntitlements(),
  });
}
