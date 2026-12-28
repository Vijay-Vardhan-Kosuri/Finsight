import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 23 (GBP)", () => {
  it("formats 2839.35 in GBP without throwing", () => {
    const formatted = formatCurrency(2839.35, "GBP");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(23)).toContain("%");
  });
});
