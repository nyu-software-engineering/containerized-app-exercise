![Lint-free](https://github.com/nyu-software-engineering/containerized-app-exercise/actions/workflows/lint.yml/badge.svg)

# Containerized App Exercise

Build a containerized app that uses machine learning. See [instructions](./instructions.md) for details.

## Scan a package date

With `MOCK_OCR=1`, open **Scan a photo** and choose a JPEG or PNG. Check the
preview and submit the photo. The confirmation page shows the example OCR
result and fills in the date when there is one eligible candidate.

If several dates are recognized, use **Use date** next to an eligible date to
fill the date and label immediately. The page keeps your unsaved details,
focuses the date field, and waits for you to choose **Save food**.
Production dates are shown for reference. You can also enter a date manually.

Check the package, enter the food details, and choose **Save food**. You can
correct the suggested date before saving. Uploading a photo alone does not add
a food to Inventory. Submitting the same scan again keeps one inventory entry.

Open **Scan activity** to see recent scans and their original recognition
results, including the text and dates returned for a demo photo.
