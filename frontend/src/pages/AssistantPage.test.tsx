import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AssistantPage } from "./AssistantPage";

describe("AssistantPage", () => {
  it("renders suggested shopping prompts", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AssistantPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getByRole("heading", { name: /AI Shopping Assistant/i })).toBeInTheDocument();
    expect(screen.getByText(/Wireless headphones under \$400/i)).toBeInTheDocument();
  });
});
