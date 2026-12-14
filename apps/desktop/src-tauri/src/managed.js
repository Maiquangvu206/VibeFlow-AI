// Smoke build only. Exercise the real local command through the Admin tab.
window.addEventListener("DOMContentLoaded", () => {
  const timer = setInterval(() => {
    if (!document.querySelector("article.security")) {
      document.querySelectorAll("main nav button")[1]?.click();
      return;
    }
    if (document.querySelector("section [data-state=online]") &&
        document.querySelector("article.security [data-op=initialize]") &&
        document.querySelector("article.security dd")) {
      clearInterval(timer);
      location.replace("/__smoke/managed");
    }
  }, 150);
});
