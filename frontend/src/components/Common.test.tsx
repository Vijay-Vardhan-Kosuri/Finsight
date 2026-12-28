import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ConfirmDialog, EmptyState, ErrorState, KpiCard, LoadingState } from "./Common";

describe("Common UI Components", () => {
  it("renders LoadingState with custom message", () => {
    render(<LoadingState message="Fetching ledger..." />);
    expect(screen.getByText("Fetching ledger...")).toBeInTheDocument();
  });

  it("renders EmptyState with action button", () => {
    render(
      <EmptyState
        title="No records"
        description="Start by adding an entry."
        action={<button type="button">Add Entry</button>}
      />
    );
    expect(screen.getByText("No records")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add Entry" })).toBeInTheDocument();
  });

  it("renders ErrorState and triggers retry callback", () => {
    const onRetry = vi.fn();
    render(<ErrorState message="Network timeout" onRetry={onRetry} />);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("renders ConfirmDialog and handles confirm/cancel", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(
      <ConfirmDialog
        open={true}
        title="Delete Item"
        message="Confirm deletion?"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />
    );
    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("renders KpiCard with label, value, and sublabel", () => {
    render(<KpiCard label="Net Worth" value="$45,000.00" sublabel="+5.2% MoM" trend="up" />);
    expect(screen.getByText("Net Worth")).toBeInTheDocument();
    expect(screen.getByText("$45,000.00")).toBeInTheDocument();
    expect(screen.getByText("+5.2% MoM")).toBeInTheDocument();
  });
});
