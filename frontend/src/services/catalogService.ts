import { apiRequest } from "@/services/apiClient";
import type {
  ProductCompareResponse,
  ProductDetail,
  ProductSearchResponse,
} from "@/types/catalog";

export interface ProductSearchParams {
  q?: string;
  category?: string;
  brand?: string;
  min_price?: string;
  max_price?: string;
  in_stock_only?: boolean;
  sort_by?: "relevance" | "price_asc" | "price_desc" | "discount";
  page?: number;
  page_size?: number;
}

export const catalogService = {
  searchProducts(params: ProductSearchParams = {}): Promise<ProductSearchResponse> {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "" && value !== false) {
        query.set(key, String(value));
      }
    });
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<ProductSearchResponse>(`/catalog/products${suffix}`);
  },

  getProductDetail(slug: string): Promise<ProductDetail> {
    return apiRequest<ProductDetail>(`/catalog/products/${encodeURIComponent(slug)}`);
  },

  compareProducts(slugs: string[]): Promise<ProductCompareResponse> {
    const query = encodeURIComponent(slugs.join(","));
    return apiRequest<ProductCompareResponse>(`/catalog/compare?slugs=${query}`);
  },

  syncSimulatedCatalog(): Promise<{ message: string; upserted_mappings: number }> {
    return apiRequest<{ message: string; upserted_mappings: number }>(
      "/catalog/sync-simulated",
      { method: "POST" }
    );
  },
};
