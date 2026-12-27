"use strict";
lucide.createIcons();

const navToggle = document.getElementById("nav-toggle");
const navMenu = document.getElementById("nav-menu");
navToggle.addEventListener("click", () => {
  const open = navMenu.classList.toggle("hidden") === false;
  navMenu.classList.toggle("flex", open);
  navToggle.setAttribute("aria-expanded", String(open));
});
navMenu.addEventListener("click", (e) => {
  if (e.target.closest("a")) {
    navMenu.classList.add("hidden");
    navMenu.classList.remove("flex");
    navToggle.setAttribute("aria-expanded", "false");
  }
});

let toastTimer;
function showError(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 6000);
}
