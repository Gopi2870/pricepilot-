import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { NotFoundPage } from "./NotFoundPage";

describe("NotFoundPage", () => {
  it("renders humanized recovery links for unknown routes", () => {
    render(
      <MemoryRouter>
        <NotFoundPage />
      </MemoryRouter>
    );
    expect(
      screen.getByRole("heading", { name: /We couldn't find that page/i })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Browse Products/i })).toHaveAttribute(
      "href",
      "/explore"
    );
  });
});
