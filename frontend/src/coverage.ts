import { apiBase } from "./api";

const form = document.querySelector<HTMLFormElement>("#period")!;
const feedback = document.querySelector<HTMLDivElement>("#feedback")!;
const sample = document.querySelector<HTMLButtonElement>("#sample")!;
let pending: AbortController | undefined;

function clear() {
  pending?.abort();
  pending = undefined;
  feedback.replaceChildren();
}
form.addEventListener("input", clear);
sample.hidden = false;
sample.addEventListener("click", () => {
  clear();
  const values: Record<string, string> = {
    policy_start: "2027-04-01",
    policy_end: "2027-04-30",
    work_start: "2027-04-26",
    work_end: "2027-05-03",
  };
  for (const [key, value] of Object.entries(values)) {
    (form.elements.namedItem(key) as HTMLInputElement).value = value;
  }
  form.querySelector<HTMLButtonElement>('[type="submit"]')!.focus();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  clear();
  const controller = new AbortController();
  pending = controller;
  const timeout = setTimeout(() => controller.abort(), 90000);
  feedback.textContent = "Checking dates with the API…";
  const slow = setTimeout(() => {
    if (pending === controller)
      feedback.textContent =
        "Still connecting. The free service can take a moment to wake up.";
  }, 4500);
  try {
    const params = new URLSearchParams();
    new FormData(form).forEach((value, key) => params.set(key, String(value)));
    const response = await fetch(apiBase + "/public/coverage?" + params, {
      headers: { Accept: "application/json" },
      credentials: "omit",
      cache: "no-store",
      signal: controller.signal,
    });
    if (pending !== controller) return;
    if (response.status === 429) {
      feedback.textContent =
        "The public desk is busy. Your dates are still here. Try again in a moment.";
      return;
    }
    if (response.status === 422) {
      feedback.textContent =
        "Check the dates. Each end date must be on or after its start date.";
      return;
    }
    if (!response.ok) throw Error("unavailable");
    const body = await response.json();
    if (pending !== controller) return;
    if (
      typeof body.message !== "string" ||
      typeof body.title !== "string" ||
      !Number.isInteger(body.gap_days)
    )
      throw Error("invalid");
    const heading = document.createElement("h2");
    heading.textContent = body.title;
    const details = document.createElement("p");
    details.textContent = body.message;
    const scope = document.createElement("p");
    scope.className = "note";
    scope.textContent =
      "This checks dates only. Confirm the certificate, named insured and policy terms separately.";
    feedback.replaceChildren(heading, details, scope);
  } catch {
    if (pending === controller)
      feedback.textContent =
        "The API did not return a result. Your dates are still here. Select Check work dates to retry.";
  } finally {
    clearTimeout(slow);
    clearTimeout(timeout);
    if (pending === controller) pending = undefined;
  }
});
