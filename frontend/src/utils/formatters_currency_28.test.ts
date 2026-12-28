import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 28 (USD)", () => {
  it("formats 3456.6 in USD without throwing", () => {
    const formatted = formatCurrency(3456.6, "USD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(28)).toContain("%");
  });
});
