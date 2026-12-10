import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AdminRevenuePage } from "./AdminRevenuePage";

describe("AdminRevenuePage", () => {
  it("renders Revenue & Affiliate Attribution heading", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AdminRevenuePage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByRole("heading", { name: /Revenue & Affiliate Attribution/i })
    ).toBeInTheDocument();
  });
});
