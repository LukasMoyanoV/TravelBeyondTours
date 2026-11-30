
(() => {
  "use strict";

  const navigation = document.querySelector(".home-navigation");
  const toggle = document.getElementById("menu-toggle");
  const links = document.getElementById("nav-links");

  if (!navigation || !toggle || !links) return;

  navigation.classList.add("is-enhanced");

  const mobileViewport = window.matchMedia(
    "(max-width: 1050px)"
  );

  function setMenu(open) {
    toggle.setAttribute("aria-expanded", String(open));
    links.classList.toggle("is-open", open);
  }

  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") === "true";
    setMenu(!open);
  });

  links.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      setMenu(false);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (
      event.key === "Escape" &&
      toggle.getAttribute("aria-expanded") === "true"
    ) {
      setMenu(false);
      toggle.focus();
    }
  });

  document.addEventListener("click", (event) => {
    if (!navigation.contains(event.target)) {
      setMenu(false);
    }
  });

  mobileViewport.addEventListener("change", () => {
    setMenu(false);
  });

  setMenu(false);
})();
