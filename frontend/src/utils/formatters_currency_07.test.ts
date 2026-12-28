import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 07 (USD)", () => {
  it("formats 864.15 in USD without throwing", () => {
    const formatted = formatCurrency(864.15, "USD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(7)).toContain("%");
  });
});
