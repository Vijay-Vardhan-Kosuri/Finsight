import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 18 (CAD)", () => {
  it("formats 2222.1 in CAD without throwing", () => {
    const formatted = formatCurrency(2222.1, "CAD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(18)).toContain("%");
  });
});
