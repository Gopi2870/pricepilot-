import { render, screen } from "@testing-library/react";
import { beforeAll, describe, expect, it } from "vitest";
import type { PriceForecast } from "@/types/intelligence";
import { PriceForecastPanel } from "./PriceForecastPanel";

beforeAll(() => {
  if (typeof globalThis.ResizeObserver === "undefined") {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    };
  }
});

const sampleForecast: PriceForecast = {
  product_id: "prod-1",
  product_slug: "studio-headphones",
  product_title: "Studio Headphones",
  current_best_price: "249.00",
  horizon_days: 14,
  predicted_price: "229.00",
  lower_bound: "215.00",
  upper_bound: "242.00",
  confidence_score: 0.84,
  recommendation_action: "wait",
  explanation: "Prices typically dip by ~8% ahead of seasonal promotions.",
  algorithm: "gbt_ensemble",
  predicted_for_date: "2026-12-24",
  discount_assessment: {
    genuine_score: 0.78,
    is_genuine_deal: true,
    suspicious_list_inflation: false,
    savings_vs_median: "12.00",
    verdict: "Solid genuine discount",
  },
};

describe("PriceForecastPanel", () => {
  it("renders forecast guidance, confidence range, and horizon selector", () => {
    render(<PriceForecastPanel forecast={sampleForecast} horizonDays={14} />);
    expect(screen.getByText(/AI Price Outlook \(14-Day Window\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Consider waiting/i)).toBeInTheDocument();
    expect(screen.getByText(/\$229\.00/)).toBeInTheDocument();
    expect(screen.getByText(/84% \(gbt_ensemble\)/i)).toBeInTheDocument();
  });

  it("renders humanized fallback when history is unavailable", () => {
    render(<PriceForecastPanel forecast={null} horizonDays={14} />);
    expect(
      screen.getByText(/We haven't collected enough price history for this product yet\./i)
    ).toBeInTheDocument();
  });
});
