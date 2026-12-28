import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 06 (JPY)", () => {
  it("formats 740.7 in JPY without throwing", () => {
    const formatted = formatCurrency(740.7, "JPY");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(6)).toContain("%");
  });
});
