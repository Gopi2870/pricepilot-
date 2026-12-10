import { apiRequest } from "@/services/apiClient";
import type { AssistantChatResponse, RecommendationItem } from "@/types/assistant";

export const assistantService = {
  chat(message: string, sessionId = "web-session"): Promise<AssistantChatResponse> {
    return apiRequest<AssistantChatResponse>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify({ message, session_id: sessionId }),
    });
  },

  getRecommendations(params?: { q?: string; max_budget?: string }): Promise<RecommendationItem[]> {
    const query = new URLSearchParams();
    if (params?.q) query.set("q", params.q);
    if (params?.max_budget) query.set("max_budget", params.max_budget);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<RecommendationItem[]>(`/assistant/recommendations${suffix}`);
  },
};
