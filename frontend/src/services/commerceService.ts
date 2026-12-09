import { apiRequest } from "@/services/apiClient";
import type { CheckoutResponse, PlanInfo, Subscription } from "@/types/commerce";

export const commerceService = {
  listPlans(): Promise<PlanInfo[]> {
    return apiRequest<PlanInfo[]>("/commerce/plans");
  },

  getMySubscription(): Promise<Subscription> {
    return apiRequest<Subscription>("/commerce/subscription");
  },

  upgradeToPro(billingCycle: "monthly" | "yearly"): Promise<CheckoutResponse> {
    return apiRequest<CheckoutResponse>("/commerce/subscription/checkout", {
      method: "POST",
      body: JSON.stringify({ plan_tier: "premium", billing_cycle: billingCycle }),
    });
  },
};
