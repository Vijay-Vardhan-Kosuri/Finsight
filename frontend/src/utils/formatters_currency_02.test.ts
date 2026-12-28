import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 02 (GBP)", () => {
  it("formats 246.9 in GBP without throwing", () => {
    const formatted = formatCurrency(246.9, "GBP");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(2)).toContain("%");
  });
});
