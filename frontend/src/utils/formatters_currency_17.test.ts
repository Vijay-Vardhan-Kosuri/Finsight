import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 17 (INR)", () => {
  it("formats 2098.65 in INR without throwing", () => {
    const formatted = formatCurrency(2098.65, "INR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(17)).toContain("%");
  });
});
