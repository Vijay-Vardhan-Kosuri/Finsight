import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 21 (USD)", () => {
  it("formats 2592.4500000000003 in USD without throwing", () => {
    const formatted = formatCurrency(2592.4500000000003, "USD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(21)).toContain("%");
  });
});
