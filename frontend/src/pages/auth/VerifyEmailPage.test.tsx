import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { VerifyEmailPage } from "./VerifyEmailPage";

vi.mock("../../context/ToastContext", () => ({
  useToast: () => ({ showToast: vi.fn() }),
}));

describe("VerifyEmailPage", () => {
  it("renders Verify Email Address form", () => {
    render(
      <MemoryRouter>
        <VerifyEmailPage />
      </MemoryRouter>
    );
    expect(screen.getByRole("heading", { name: /Verify Email Address/i })).toBeInTheDocument();
  });
});
