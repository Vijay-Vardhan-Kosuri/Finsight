import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 22 (EUR)", () => {
  it("formats 2715.9 in EUR without throwing", () => {
    const formatted = formatCurrency(2715.9, "EUR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(22)).toContain("%");
  });
});
