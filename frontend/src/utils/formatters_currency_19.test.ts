import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 19 (AUD)", () => {
  it("formats 2345.55 in AUD without throwing", () => {
    const formatted = formatCurrency(2345.55, "AUD");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(19)).toContain("%");
  });
});
