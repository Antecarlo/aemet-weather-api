import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { App } from "./App";

test("shows the console title", () => {
  render(<App />);

  const title = screen.getByRole("heading", { level: 1 });

  expect(title.textContent).toBe("Station comparison: Juan Carlos I / Gabriel de Castilla");
});
