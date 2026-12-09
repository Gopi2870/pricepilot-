import { apiRequest } from "@/services/apiClient";
import type { PriceForecast, RankedDeal } from "@/types/intelligence";

export const intelligenceService = {
  getProductForecast(slug: string, horizonDays = 14): Promise<PriceForecast> {
    return apiRequest<PriceForecast>(
      `/intelligence/products/${encodeURIComponent(slug)}/forecast?horizon_days=${horizonDays}`
    );
  },

  listVerifiedDeals(): Promise<RankedDeal[]> {
    return apiRequest<RankedDeal[]>("/intelligence/deals");
  },
};
