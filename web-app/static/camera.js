"use strict";

const input = document.querySelector("#photo");
const preview = document.querySelector(".camera-preview");
const image = document.querySelector("#photo-preview");
let imageUrl;

function previewFile() {
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  const selected = input.files[0];
  imageUrl = selected ? URL.createObjectURL(selected) : null;
  if (imageUrl) {
    image.src = imageUrl;
  } else {
    image.removeAttribute("src");
  }
  image.hidden = !imageUrl;
  preview.hidden = image.hidden;
}

input.addEventListener("change", previewFile);
window.addEventListener("pageshow", previewFile);
