import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 26 (AUD)", () => {
  it("formats 3209.7000000000003 in AUD without throwing", () => {
    const formatted = formatCurrency(3209.7000000000003, "AUD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(26)).toContain("%");
  });
});
