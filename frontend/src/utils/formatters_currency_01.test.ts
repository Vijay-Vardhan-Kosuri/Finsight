import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 01 (EUR)", () => {
  it("formats 123.45 in EUR without throwing", () => {
    const formatted = formatCurrency(123.45, "EUR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(1)).toContain("%");
  });
});
