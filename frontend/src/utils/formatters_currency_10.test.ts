import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 10 (INR)", () => {
  it("formats 1234.5 in INR without throwing", () => {
    const formatted = formatCurrency(1234.5, "INR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(10)).toContain("%");
  });
});
