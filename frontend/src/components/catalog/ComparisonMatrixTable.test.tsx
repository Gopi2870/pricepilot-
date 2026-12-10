import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ComparisonMatrixTable } from "./ComparisonMatrixTable";

describe("ComparisonMatrixTable", () => {
  it("sorts offers by landed total and marks the best value store", () => {
    render(
      <ComparisonMatrixTable
        offers={[
          {
            storeName: "Store B",
            basePrice: 100,
            shippingCost: 15,
            inStock: true,
            valueScore: 81,
          },
          {
            storeName: "Store A",
            sellerName: "Official Audio",
            basePrice: 105,
            shippingCost: 0,
            inStock: true,
            valueScore: 94,
            trustScore: 0.96,
            offerUrl: "https://example.com/a",
          },
        ]}
      />
    );

    expect(screen.getByText(/Best Value/i)).toBeInTheDocument();
    expect(screen.getByText(/Free shipping/i)).toBeInTheDocument();
    expect(screen.getByText(/Official Audio \(96% trust\)/i)).toBeInTheDocument();
  });

  it("shows a humanized empty state when no offers exist", () => {
    render(<ComparisonMatrixTable offers={[]} />);
    expect(
      screen.getByText(/We don't have store offers to compare for this product yet\./i)
    ).toBeInTheDocument();
  });
});
