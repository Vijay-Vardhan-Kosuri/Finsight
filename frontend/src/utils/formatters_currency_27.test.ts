import { describe, expect, it } from "vitest";
import { formatCurrency, formatPercent } from "./formatters";

describe("Currency formatting case 27 (JPY)", () => {
  it("formats 3333.15 in JPY without throwing", () => {
    const formatted = formatCurrency(3333.15, "JPY");
    expect(formatted.length).toBeGreaterThan(0);
    expect(formatPercent(27)).toContain("%");
  });
});
