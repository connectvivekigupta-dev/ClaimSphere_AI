import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("ClaimSphere AI App", () => {
  it("renders LandingAuth start page and signs into light-mode dashboard", async () => {
    sessionStorage.clear();
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [],
    } as Response);

    render(<App />);
    expect(screen.getByText("ClaimSphere AI")).toBeDefined();
    expect(screen.getByText(/Intelligent Agentic Insurance Claims Management Platform/i)).toBeDefined();

    const enterBtn = screen.getByRole("button", { name: /Issue Session Token & Enter Platform/i });
    fireEvent.click(enterBtn);

    expect(await screen.findByText("Claims Intelligence Dashboard")).toBeDefined();
  });
});
