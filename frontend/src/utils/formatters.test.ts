import { describe, expect, it } from "vitest";
import { formatBytes, formatCurrency, formatDate, formatPercent } from "./formatters";

describe("formatters", () => {
  it("formats USD currency accurately", () => {
    expect(formatCurrency(1250.5, "USD")).toBe("$1,250.50");
    expect(formatCurrency("99.9", "USD")).toBe("$99.90");
  });

  it("handles non-finite currency gracefully", () => {
    expect(formatCurrency("invalid", "USD")).toBe("$0.00");
  });

  it("formats percentages and byte sizes", () => {
    expect(formatPercent(42.345)).toBe("42.3%");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
  });

  it("formats valid dates and returns fallback on empty", () => {
    expect(formatDate(null)).toBe("-");
    expect(formatDate("2026-03-15")).toContain("2026");
  });
});
