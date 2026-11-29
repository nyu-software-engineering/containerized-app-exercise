const fileInput = document.querySelector("#receipt-file");
const preview = document.querySelector("#preview");
const message = document.querySelector("#message");
const removeButton = document.querySelector("#remove-receipt");
const scanButton = document.querySelector("#scan-receipt");
const ALLOWED_TYPES = new Set(["image/png", "image/jpeg"]);
const MAX_BYTES = 5_000_000;

let previewUrl = null;
let selectionVersion = 0;
let scanController = null;

function clearPreview() {
  resetReceiptScan();
  preview.hidden = true;
  preview.removeAttribute("src");

  if (previewUrl !== null) {
    URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
}

function resetSelection(text = "") {
  selectionVersion += 1;
  clearPreview();

  fileInput.value = "";
  fileInput.removeAttribute("aria-invalid");
  removeButton.disabled = true;
  message.textContent = text;
}

function rejectFile(text) {
  resetSelection(text);
  fileInput.setAttribute("aria-invalid", "true");
}

fileInput.addEventListener("change", async () => {
  const file = fileInput.files[0];

  if (!file) {
    resetSelection();
    return;
  }

  const thisSelection = ++selectionVersion;

  clearPreview();
  fileInput.removeAttribute("aria-invalid");
  removeButton.disabled = false;

  if (!ALLOWED_TYPES.has(file.type)) {
    rejectFile("Choose a PNG or JPEG image.");
    return;
  }

  if (file.size === 0) {
    rejectFile("This file is empty. Choose another image.");
    return;
  }

  if (file.size > MAX_BYTES) {
    rejectFile("This image is too large. The limit is 5 MB.");
    return;
  }

  message.textContent = "Checking image…";

  const url = URL.createObjectURL(file);
  previewUrl = url;

  const image = new Image();
  image.src = url;

  try {
    await image.decode();

    // A newer selection or removal makes this result obsolete.
    if (thisSelection !== selectionVersion) {
      return;
    }

    preview.src = url;
    preview.hidden = false;
    scanButton.disabled = false;
    message.textContent = `Preview ready: ${file.name}`;
  } catch {
    if (thisSelection !== selectionVersion) {
      return;
    }

    rejectFile("This image could not be opened. Choose another image.");
  }
});

removeButton.addEventListener("click", () => {
  resetSelection("Receipt removed.");
  fileInput.focus();
});

const reviewForm = document.querySelector("#receipt-review");
const reviewMessage = document.querySelector("#review-message");

function centsToInput(cents) {
  if (cents === null || cents === undefined) {
    return "";
  }

  return (cents / 100).toFixed(2);
}

function clearReviewForm() {
  reviewForm.reset();
  reviewMessage.textContent = "";
}

function fillReviewForm(receipt) {
  clearReviewForm();

  const fields = reviewForm.elements;

  fields.namedItem("merchant").value = receipt.merchant ?? "";
  fields.namedItem("date").value = receipt.date ?? "";

  fields.namedItem("subtotal").value =
    centsToInput(receipt.subtotal_cents);

  fields.namedItem("tax").value =
    centsToInput(receipt.tax_cents);

  fields.namedItem("total").value =
    centsToInput(receipt.total_cents);

  fields.namedItem("category").value = receipt.category ?? "";
}

// A different image needs a fresh review form.
fileInput.addEventListener("change", clearReviewForm);
removeButton.addEventListener("click", clearReviewForm);

reviewForm.addEventListener("input", () => {
  reviewMessage.textContent = "";
});

reviewForm.addEventListener("submit", (event) => {
  // Keep the browser on this page.
  event.preventDefault();

  if (preview.hidden) {
    reviewMessage.textContent = "Choose a valid receipt image first.";
    return;
  }

  reviewMessage.textContent = "Receipt details checked.";
});
function setReviewDisabled(disabled) {
  for (const control of reviewForm.elements) {
    control.disabled = disabled;
  }
}

function resetReceiptScan() {
  if (scanController !== null) {
    scanController.abort();
  }

  scanController = null;
  scanButton.disabled = true;
  scanButton.textContent = "Scan receipt";
  setReviewDisabled(false);
}

async function scanReceipt() {
  const file = fileInput.files[0];

  if (!file || preview.hidden || scanController !== null) {
    return;
  }

  const controller = new AbortController();
  const version = selectionVersion;

  scanController = controller;
  scanButton.disabled = true;
  scanButton.textContent = "Scanning…";
  setReviewDisabled(true);
  message.textContent = "Reading your receipt…";

  try {
    const response = await fetch("/api/receipts/scan", {
      method: "POST",
      headers: {
        "Content-Type": file.type,
      },
      body: file,
      signal: controller.signal,
    });

    const result = await response.json();

    if (
      scanController !== controller ||
      version !== selectionVersion
    ) {
      return;
    }

    if (!response.ok) {
      message.textContent =
        typeof result.error === "string"
          ? result.error
          : "Scanning failed. Please try again.";
      return;
    }

    fillReviewForm(result);
    message.textContent =
      "Receipt scanned. Review and correct the details.";
  } catch (error) {
    if (
      scanController !== controller ||
      version !== selectionVersion ||
      error.name === "AbortError"
    ) {
      return;
    }

    message.textContent =
      "Could not scan the receipt. Please try again.";
  } finally {
    if (scanController === controller) {
      scanController = null;
      scanButton.disabled = preview.hidden;
      scanButton.textContent = "Scan receipt";
      setReviewDisabled(false);
    }
  }
}

scanButton.addEventListener("click", scanReceipt);