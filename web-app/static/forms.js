"use strict";

document.querySelectorAll("button[data-date]").forEach((button) => {
  button.addEventListener("click", () => {
    const date = document.querySelector("#food-date");
    date.value = button.dataset.date;
    document.querySelector("#food-label").value = button.dataset.label;
    date.focus();
  });
});

document.querySelectorAll("button[data-pending]").forEach((button) => {
  const original = button.textContent;
  button.form.addEventListener("submit", (event) => {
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
