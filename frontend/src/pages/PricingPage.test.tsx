import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { PricingPage } from "./PricingPage";

describe("PricingPage", () => {
  it("renders membership heading and billing cycle toggle", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <PricingPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByRole("heading", { name: /Start free, upgrade only if you want deeper alerts/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Monthly/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Yearly/i })).toBeInTheDocument();
  });
});
