import { render } from "@testing-library/react";
import { expect, it } from "vitest";
import { CitedName } from "./CitedName";

it.each([
  ["Orchid Metal Works Ltd", "Orchid Metal Trading Ltd", "Works"],
  ["Orchid Ltd", "Orchid Ltd", undefined],
  ["Orchid Ltd", undefined, undefined],
  ["  Orchid Ltd", "Orchid Ltd", "  "],
  ["Orchid Ltd", "Orchid Metal Ltd", undefined],
])(
  "preserves the exact source and emphasizes only visible differences",
  (value, other, change) => {
    const { container } = render(<CitedName value={value!} other={other} />);
    expect(container.textContent).toBe(value);
    expect(container.querySelector("mark")?.textContent).toBe(change);
  },
);
