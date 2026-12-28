import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 09 (GBP)", () => {
  it("formats 1111.05 in GBP without throwing", () => {
    const formatted = formatCurrency(1111.05, "GBP");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(9)).toContain("%");
  });
});
