import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { RecommendationsPage } from "./RecommendationsPage";

describe("RecommendationsPage", () => {
  it("renders Personalized Recommendations heading and budget optimizer", () => {
    const qc = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <RecommendationsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByRole("heading", { name: /Personalized Recommendations/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Optimize Bundle/i })
    ).toBeInTheDocument();
  });
});
