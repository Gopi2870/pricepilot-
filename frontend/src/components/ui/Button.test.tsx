import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Button } from "./Button";

describe("Button", () => {
  it("renders label and disables when loading", () => {
    render(<Button isLoading>Save alert</Button>);
    const btn = screen.getByRole("button", { name: /Save alert/i });
    expect(btn).toBeDisabled();
  });

  it("renders secondary variant cleanly", () => {
    render(<Button variant="secondary">Cancel</Button>);
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
  });
});
