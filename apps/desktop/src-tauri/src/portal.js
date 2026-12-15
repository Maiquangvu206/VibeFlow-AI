// Injected only into a smoke build launched explicitly with a disposable profile.
window.addEventListener("DOMContentLoaded", async () => {
  const find = selector => document.querySelector(selector);
  const wait = async predicate => {
    for (let i = 0; i < 180; i++) {
      if (predicate()) return;
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    throw Error("timeout");
  };
  const call = async operation => JSON.parse(await window.__TAURI_INTERNALS__.invoke("security", {operation}));
  const portal = request => call("portal " + JSON.stringify(request));
  const input = (selector, text) => {
    const field = find(".portal " + selector);
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(field), "value").set.call(field, text);
    field.dispatchEvent(new Event("input", {bubbles:true}));
  };
  const click = async (selector, done) => {
    await wait(() => find(selector)?.matches(":enabled"));
    find(selector).click();
    await wait(() => find(".portal:enabled") && done());
  };
  const title = name => find(".portal h2")?.textContent === name;
  const history = () => find(".portal ol")?.textContent || "";
  const create = async name => {
    input("> input", name);
    await click(".portal > button:nth-of-type(2)", () => title(name + " · v0"));
  };
  const propose = async (text, impact) => {
    input("textarea", text);
    if (impact) input("> input:last-of-type", impact);
    await click(".portal > button:last-of-type", () => find(".portal code")?.textContent.length === 64);
  };
  let stage = 50;
  try {
    await wait(() => find("main nav button") && find("[data-state=online]"));
    document.querySelectorAll("main nav button")[1].click();
    await wait(() => find("article.security [data-op=initialize]") && find("article.security dd"));
    if ((await call("status")).project !== null || !(await call("initialize")).project) throw Error();
    find("main nav button").click();
    await wait(() => find(".portal"));
    stage = 51;
    await create("Alpha");
    input("textarea", "alpha-private");
    await click(".portal textarea + button", () => history().includes("alpha-private"));
    stage = 52;
    const transfer = new DataTransfer();
    transfer.items.add(new File(["safe fixture"], "alpha.md", {type:"text/markdown"}));
    const file = find(".portal input[type=file]");
    file.files = transfer.files;
    file.dispatchEvent(new Event("change", {bubbles:true}));
    await wait(() => history().includes("alpha.md"));
    stage = 53;
    await propose("baseline-one");
    const hash = find(".portal code").textContent;
    await click(".portal section button:first-of-type", () => title("Alpha · v1"));
    stage = 54;
    await propose("change-rejected", "test impact");
    await click(".portal section button:last-of-type", () => !find(".portal code") && title("Alpha · v1"));
    await propose("baseline-two", "updated scope");
    await click(".portal section button:first-of-type", () => title("Alpha · v2"));
    stage = 55;
    await create("Beta");
    if (history().includes("alpha") || history().includes("baseline")) throw Error();
    const {projects} = await portal({op:"list"});
    const id = name => Object.keys(projects).find(key => projects[key] === name);
    for (const req of [
      {op:"change",project:id("Alpha"),target:"1",text:"stale",impact:"stale"},
      {op:"approve",project:id("Beta"),target:hash}
    ]) if ((await portal(req)).error !== "denied") throw Error();
    stage = 56;
    await click(".portal > button:first-of-type", () => !find(".portal h2"));
    const open = async name => {
      const button = Array.from(document.querySelectorAll(".portal > div > button"))
        .find(el => el.textContent === name);
      button.click();
      await wait(() => find(".portal h2")?.textContent.startsWith(name));
    };
    await open("Alpha");
    if (!title("Alpha · v2") || !["baseline-one","baseline-two","change-rejected","alpha.md","alpha-private"]
      .every(item => history().includes(item)) || history().includes("stale")) throw Error();
    await open("Beta");
    if (find(".portal ol").children.length !== 1) throw Error();
    location.replace("/__smoke/portal");
  } catch {
    location.replace("/__smoke/failed?" + stage);
  }
});
