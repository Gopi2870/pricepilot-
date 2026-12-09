import { apiRequest } from "@/services/apiClient";
import type {
  AdvancedForecast,
  PriceForecast,
  ProductInsights,
  RankedDeal,
} from "@/types/intelligence";

export const intelligenceService = {
  getProductForecast(slug: string, horizonDays = 14): Promise<PriceForecast> {
    return apiRequest<PriceForecast>(
      `/intelligence/products/${encodeURIComponent(slug)}/forecast?horizon_days=${horizonDays}`
    );
  },

  getAdvancedForecast(slug: string, horizonDays = 14): Promise<AdvancedForecast> {
    return apiRequest<AdvancedForecast>(
      `/forecasting/products/${encodeURIComponent(slug)}/predict?horizon_days=${horizonDays}`
    );
  },

  listVerifiedDeals(): Promise<RankedDeal[]> {
    return apiRequest<RankedDeal[]>("/intelligence/deals");
  },

  getProductInsights(slug: string): Promise<ProductInsights> {
    return apiRequest<ProductInsights>(
      `/product-intelligence/products/${encodeURIComponent(slug)}/insights`
    );
  },
};
