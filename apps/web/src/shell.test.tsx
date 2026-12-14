// @vitest-environment jsdom
import { ready } from "@vibeflow/contracts";
import { Shell } from "@vibeflow/ui";
import { act } from "react";
import { createRoot } from "react-dom/client";
import { expect, it, vi } from "vitest";

it("renders client, switches languages and retries from admin", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  const host = document.createElement("div");
  const root = createRoot(host);
  const probe = vi.fn().mockResolvedValueOnce(false).mockResolvedValue(true);
  await act(async () => root.render(<Shell probe={probe}/>));
  const select = host.querySelector("select");
  if (!select) throw new Error("select");
  for (const [lang, label] of [["vi","Khách hàng"],["ja","クライアント"],["en","Client"]]) {
    select.value = lang;
    await act(async () => { select.dispatchEvent(new Event("change",{bubbles:true})); });
    expect(host.querySelector("h1")?.textContent).toBe(label);
  }
  expect(host.textContent).toContain("Unavailable");
  await act(async () => host.querySelectorAll("button")[1].click());
  expect(host.querySelector("h1")?.textContent).toBe("Admin");
  await act(async () => host.querySelectorAll("button")[2].click());
  expect(host.textContent).toContain("Ready");
  await act(async () => root.unmount());
  vi.unstubAllGlobals();
});

it("accepts only the minimal health response", async () => {
  for (const body of [{status:"ok"}, {status:"ok", extra:true}, null]) {
    vi.stubGlobal("fetch", async () => Response.json(body));
    expect(await ready(new AbortController().signal)).toBe(body?.status==="ok" && !body.extra);
  }
  vi.unstubAllGlobals();
});
