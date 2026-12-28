import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 03 (INR)", () => {
  it("formats 370.35 in INR without throwing", () => {
    const formatted = formatCurrency(370.35, "INR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(3)).toContain("%");
  });
});
