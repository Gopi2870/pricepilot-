import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AlertRuleEditor } from "./AlertRuleEditor";

describe("AlertRuleEditor", () => {
  it("applies preset target price and submits alert rule", () => {
    const onSave = vi.fn();
    render(
      <AlertRuleEditor
        productTitle="Studio Monitor"
        currentPrice={200}
        historicalLowPrice={149}
        onSave={onSave}
      />
    );

    fireEvent.click(screen.getByRole("button", { name: /Match historical low \(\$149\.00\)/i }));
    fireEvent.click(screen.getByRole("button", { name: /Save Price Alert/i }));

    expect(onSave).toHaveBeenCalledWith({
      targetPrice: 149,
      notifyEmail: true,
      notifyPush: true,
    });
  });

  it("validates invalid target price before submitting", () => {
    const onSave = vi.fn();
    render(
      <AlertRuleEditor productTitle="Studio Monitor" currentPrice={200} onSave={onSave} />
    );

    fireEvent.change(screen.getByLabelText(/Target price/i), { target: { value: "0" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Price Alert/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/greater than \$0/i);
    expect(onSave).not.toHaveBeenCalled();
  });
});
