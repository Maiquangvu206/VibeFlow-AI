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

it("shows verified status, then clears it after an IPC failure", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  const control = vi.fn().mockResolvedValueOnce(JSON.stringify({
    project:null, usage:{cpu_percent:17}, stopped:false, sandbox:"blocked", vault:false
  })).mockRejectedValueOnce(new Error());
  const host = document.createElement("div");
  const root = createRoot(host);
  await act(async () => root.render(<Shell probe={async()=>true} control={control}/>));
  await act(async () => host.querySelectorAll<HTMLButtonElement>("nav button")[1].click());
  expect(host.querySelectorAll("aside button")).toHaveLength(10);
  expect(host.querySelector("dd")?.textContent).toBe("17");
  await act(async ()=>host.querySelector<HTMLButtonElement>("[data-op=stop]")?.click());
  expect(control).toHaveBeenLastCalledWith("stop");
  expect(host.querySelector("dd")).toBeNull();
  expect(host.querySelector("article [aria-live]")?.textContent).toBeTruthy();
  await act(async () => root.unmount());
  vi.unstubAllGlobals();
});
