import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 05 (AUD)", () => {
  it("formats 617.25 in AUD without throwing", () => {
    const formatted = formatCurrency(617.25, "AUD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(5)).toContain("%");
  });
});
