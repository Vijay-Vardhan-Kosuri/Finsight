import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 24 (INR)", () => {
  it("formats 2962.8 in INR without throwing", () => {
    const formatted = formatCurrency(2962.8, "INR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(24)).toContain("%");
  });
});
