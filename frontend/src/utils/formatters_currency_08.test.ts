import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 08 (EUR)", () => {
  it("formats 987.6 in EUR without throwing", () => {
    const formatted = formatCurrency(987.6, "EUR");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(8)).toContain("%");
  });
});
