import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { useAuthStore } from "@/stores/authStore";
import { AlertsPage } from "./AlertsPage";

describe("AlertsPage", () => {
  it("prompts guests to sign in before managing alerts", () => {
    useAuthStore.getState().clearSession();
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AlertsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(
      screen.getByText(/Sign in to manage price alerts and wishlists/i)
    ).toBeInTheDocument();
  });
});
