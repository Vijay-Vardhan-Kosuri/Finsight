import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 20 (JPY)", () => {
  it("formats 2469.0 in JPY without throwing", () => {
    const formatted = formatCurrency(2469.0, "JPY");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(20)).toContain("%");
  });
});
