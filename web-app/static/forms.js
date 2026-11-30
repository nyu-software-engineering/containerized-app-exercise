"use strict";

document.querySelectorAll("button[data-pending]").forEach((button) => {
  const original = button.textContent;
  button.form.addEventListener("submit", (event) => {
    if (event.submitter && event.submitter !== button) return;
    if (button.disabled) {
      event.preventDefault();
      return;
    }
    button.disabled = true;
    button.textContent = button.dataset.pending;
  });
  window.addEventListener("pageshow", () => {
    button.disabled = false;
    button.textContent = original;
  });
});
