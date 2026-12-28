import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { ResetPasswordPage } from "./ResetPasswordPage";

vi.mock("../../context/ToastContext", () => ({
  useToast: () => ({ showToast: vi.fn() }),
}));

describe("ResetPasswordPage", () => {
  it("renders Set New Password form", () => {
    render(
      <MemoryRouter>
        <ResetPasswordPage />
      </MemoryRouter>
    );
    expect(screen.getByRole("heading", { name: /Set New Password/i })).toBeInTheDocument();
  });
});
