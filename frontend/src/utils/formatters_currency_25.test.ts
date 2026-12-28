import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 25 (CAD)", () => {
  it("formats 3086.25 in CAD without throwing", () => {
    const formatted = formatCurrency(3086.25, "CAD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(25)).toContain("%");
  });
});
