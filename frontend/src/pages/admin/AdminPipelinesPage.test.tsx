import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AdminPipelinesPage } from "./AdminPipelinesPage";

describe("AdminPipelinesPage", () => {
  it("renders Data Pipelines & Freshness SLAs heading and DLQ replay action", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AdminPipelinesPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByRole("heading", { name: /Data Pipelines & Freshness SLAs/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Replay Due DLQ Items/i })
    ).toBeInTheDocument();
  });
});
