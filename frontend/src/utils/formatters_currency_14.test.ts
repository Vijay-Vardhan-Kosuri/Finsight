import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 14 (USD)", () => {
  it("formats 1728.3 in USD without throwing", () => {
    const formatted = formatCurrency(1728.3, "USD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(14)).toContain("%");
  });
});
