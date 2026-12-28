import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 29 (EUR)", () => {
  it("formats 3580.05 in EUR without throwing", () => {
    const formatted = formatCurrency(3580.05, "EUR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(29)).toContain("%");
  });
});
