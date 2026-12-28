import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 15 (EUR)", () => {
  it("formats 1851.75 in EUR without throwing", () => {
    const formatted = formatCurrency(1851.75, "EUR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(15)).toContain("%");
  });
});
