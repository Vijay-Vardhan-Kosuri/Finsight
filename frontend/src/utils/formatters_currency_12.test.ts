import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 12 (AUD)", () => {
  it("formats 1481.4 in AUD without throwing", () => {
    const formatted = formatCurrency(1481.4, "AUD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(12)).toContain("%");
  });
});
