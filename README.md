# Accessibility Contrast Ratio Report Generator

This automated tool extracts text from images (like mobile app screenshots) and computes the exact color contrast ratio of the text against its background. It automatically compares the extracted ratio against the **WCAG 2.1 AA (4.5:1)** standard and generates an interactive HTML report to help you review accessibility failures.

## Features

- **Batch Processing:** Can process a single image or an entire folder of images in one go.
- **Computer Vision Pipeline:** Uses `pytesseract` to find localized text and its bounding box, and `opencv-python` with K-Means clustering to identify exact foreground and background colors.
- **Detailed HTML Report:** The output includes the extracted snippet, its original source image, color hex codes with visual color boxes, calculated contrast ratio, and a strict Pass/Fail status column against the 4.5:1 requirement.

## Requirements

The core script requires Python 3. You also need Tesseract installed on your system.

### Install System Dependencies (macOS)
```bash
brew install tesseract
```

### Setup Python Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install opencv-python pytesseract numpy Pillow scikit-learn
```

## How to Use

The script uses a command-line interface. You must provide an `input_path` which can be either a specific image file or a directory path containing multiple images.

### 1. Process a Single Image
To generate a report for a specific image file, run the script and point it to the image:
```bash
python generate_report.py "WhatsApp Image 2026-03-25 at 11.36.41.jpeg"
```

### 2. Process Multiple Images in a Folder
If you want to review all `.jpg`, `.jpeg`, `.png`, and `.webp` images within a specific directory, just pass the directory path instead of a file:
```bash
# Example syntax: python generate_report.py <path_to_folder>
python generate_report.py ./images_folder/
```

### Custom Output Name
By default, the script will output `accessibility_report.html`. If you want to name the report something else, you can use the `--output` flag:
```bash
python generate_report.py ./images_folder/ --output brand_review_report.html
```

## Output Artifacts

- `accessibility_report.html`: The human-readable table containing your final accessibility audit.
- `/crops`: A generated folder storing tiny bounding-box image crops of all identified texts. These are embedded directly into the HTML report for your reference.
