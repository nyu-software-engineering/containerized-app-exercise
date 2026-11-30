"use strict";

const video = document.querySelector("#camera");
const image = document.querySelector("#photo-preview");
const input = document.querySelector("#photo");
const preview = document.querySelector(".camera-preview");
const start = document.querySelector("#start-camera");
const capture = document.querySelector("#take-photo");
const status = document.querySelector("#camera-status");
let stream;
let imageUrl;
let cameraRequest = 0;

function message(text) {
  status.textContent = text;
  status.hidden = !text;
}

function stopCamera() {
  cameraRequest += 1;
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }
  video.srcObject = null;
  video.hidden = true;
  capture.hidden = true;
  start.disabled = false;
  start.textContent = input.files.length ? "Retake with camera" : "Use camera";
  preview.hidden = image.hidden;
}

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
  stopCamera();
}

input.addEventListener("change", () => {
  previewFile();
  message("");
});

if (navigator.mediaDevices?.getUserMedia && typeof DataTransfer !== "undefined") {
  document.querySelector(".camera-actions").hidden = false;
  start.addEventListener("click", async () => {
    const request = ++cameraRequest;
    start.disabled = true;
    message("Opening camera…");
    try {
      const opened = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1600 } },
        audio: false,
      });
      if (request !== cameraRequest) {
        opened.getTracks().forEach((track) => track.stop());
        return;
      }
      stream = opened;
      video.srcObject = stream;
      image.hidden = true;
      video.hidden = false;
      preview.hidden = false;
      capture.hidden = false;
      start.textContent = "Camera open";
      message("");
    } catch {
      if (request !== cameraRequest) return;
      previewFile();
      message("Camera unavailable. You can still choose an existing photo.");
    }
  });

  capture.addEventListener("click", () => {
    if (!video.videoWidth) {
      message("The camera is getting ready. Try again in a moment.");
      return;
    }
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 1600 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    const request = cameraRequest;
    canvas.toBlob((blob) => {
      if (request !== cameraRequest) return;
      if (!blob) {
        message("A photo could not be taken. Try again or upload a photo.");
        return;
      }
      const files = new DataTransfer();
      files.items.add(new File([blob], "camera.jpg", { type: "image/jpeg" }));
      input.files = files.files;
      previewFile();
      message("Photo ready to scan.");
    }, "image/jpeg", 0.92);
  });
}

document.querySelector("#capture-form").addEventListener("submit", stopCamera);
window.addEventListener("pagehide", stopCamera);
window.addEventListener("pageshow", previewFile);
