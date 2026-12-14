// Only compiled for CI. Observe the rendered shell without replacing fetch.
window.addEventListener("DOMContentLoaded", () => {
  const timer = setInterval(() => {
    const state = document.querySelector("main section [data-state]")?.dataset.state;
    if (state === "online" || state === "offline") {
      clearInterval(timer);
      location.replace("/__smoke/" + state);
    }
  }, 100);
});
