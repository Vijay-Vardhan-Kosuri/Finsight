import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 13 (JPY)", () => {
  it("formats 1604.8500000000001 in JPY without throwing", () => {
    const formatted = formatCurrency(1604.8500000000001, "JPY");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(13)).toContain("%");
  });
});
