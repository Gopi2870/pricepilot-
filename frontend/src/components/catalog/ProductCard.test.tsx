import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { ProductCard } from "./ProductCard";

describe("ProductCard", () => {
  it("renders price, discount, store count, and simulated badge", () => {
    render(
      <MemoryRouter>
        <ProductCard
          product={{
            id: "1",
            title: "Sony WH-1000XM5",
            slug: "sony-wh-1000xm5",
            brand_name: "Sony",
            category_name: "Headphones",
            lowest_price: "328.00",
            highest_original_price: "399.99",
            discount_percent: 18,
            store_count: 2,
            in_stock: true,
            is_simulated: true,
          }}
        />
      </MemoryRouter>
    );
    expect(screen.getByText("Sony WH-1000XM5")).toBeInTheDocument();
    expect(screen.getByText("$328.00")).toBeInTheDocument();
    expect(screen.getByText("18% off")).toBeInTheDocument();
    expect(screen.getByText("Simulated")).toBeInTheDocument();
    expect(screen.getByText("Across 2 stores")).toBeInTheDocument();
  });
});
