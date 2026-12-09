import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";

describe("App", () => {
  it("renders the PricePilot value proposition", () => {
    render(<App />);
    expect(
      screen.getByText(/Find the right product without spending hours comparing prices/i)
    ).toBeInTheDocument();
  });
});
