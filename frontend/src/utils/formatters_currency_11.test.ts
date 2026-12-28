import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 11 (CAD)", () => {
  it("formats 1357.95 in CAD without throwing", () => {
    const formatted = formatCurrency(1357.95, "CAD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(11)).toContain("%");
  });
});
