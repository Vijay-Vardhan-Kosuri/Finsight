import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 16 (GBP)", () => {
  it("formats 1975.2 in GBP without throwing", () => {
    const formatted = formatCurrency(1975.2, "GBP");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(16)).toContain("%");
  });
});
