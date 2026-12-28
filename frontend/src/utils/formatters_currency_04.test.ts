import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 04 (CAD)", () => {
  it("formats 493.8 in CAD without throwing", () => {
    const formatted = formatCurrency(493.8, "CAD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(4)).toContain("%");
  });
});
