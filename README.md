![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)

# Containerized App Exercise

Build a containerized app that uses machine learning. See [instructions](./instructions.md) for details.

## Scan a package date

With `MOCK_OCR=1`, open **Scan a photo** and choose a JPEG or PNG. Check the
preview and submit the photo. The confirmation page shows the example OCR
result and fills in the date when there is one eligible candidate.

On localhost or HTTPS, choose **Use camera** and allow camera access. Select
**Take photo** to preview the image, or **Retake with camera** to try again.
If camera access is unavailable, choose an existing JPEG or PNG instead.

If several dates are recognized, use **Use date** next to an eligible date to
fill the date and label immediately. The page keeps your unsaved details,
focuses the date field, and waits for you to choose **Save food**.
Production dates are shown for reference. You can also enter a date manually.

Check the package, enter the food details, and choose **Save food**. You can
correct the suggested date before saving. Uploading a photo alone does not add
a food to Inventory. Submitting the same scan again keeps one inventory entry.

## Scan activity

Open **Scan activity** to see the 50 most recent records from the shared scans
collection, newest first. Each entry shows its status, recognized text, and
detected dates. When recognition reports an ambiguous date or fails to read
the package, the entry shows the corresponding message or error details.

## Connect the OCR service

Set `MOCK_OCR=0` in `.env` and run `docker compose --profile full up --build -d`
from the repository root. Web sends the image to the ML service as the
multipart field `photo` at `ML_URL/scan`. Compose uses `http://ml:8000` as
the default ML URL and gives both services the same MongoDB configuration.

ML stores its result in the shared `scans` collection and returns its ID.
Web opens that stored result for review. If the request fails or the scan
cannot be found, the upload page offers manual food entry.
