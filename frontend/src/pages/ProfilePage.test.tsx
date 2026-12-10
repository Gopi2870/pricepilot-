import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { useAuthStore } from "@/stores/authStore";
import { ProfilePage } from "./ProfilePage";

describe("ProfilePage", () => {
  afterEach(() => {
    useAuthStore.getState().clearSession();
  });

  it("prompts sign-in when unauthenticated", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ProfilePage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getByRole("heading", { name: /Your PricePilot Profile/i })).toBeInTheDocument();
  });

  it("renders user details and saves notification preferences when signed in", () => {
    useAuthStore.getState().setSession({
      access_token: "tok",
      refresh_token: "ref",
      token_type: "bearer",
      user: {
        id: "u1",
        email: "alex@example.com",
        full_name: "Alex Shopper",
        avatar_url: null,
        preferred_currency: "USD",
        is_active: true,
        is_email_verified: true,
        role: "shopper",
        created_at: "2026-12-10T00:00:00Z",
      },
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ProfilePage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText(/Alex Shopper/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Save Preferences/i }));
    expect(screen.getByRole("status")).toHaveTextContent(/updated your notification preferences/i);
  });
});
