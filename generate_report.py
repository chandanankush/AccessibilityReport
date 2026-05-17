import cv2
import pytesseract
import numpy as np
import os
import math
import argparse
import glob
from PIL import Image

def get_luminance(r, g, b):
    def adjust(value):
        value = value / 255.0
        if value <= 0.03928:
            return value / 12.92
        else:
            return math.pow((value + 0.055) / 1.055, 2.4)
    r_adj = adjust(r)
    g_adj = adjust(g)
    b_adj = adjust(b)
    return 0.2126 * r_adj + 0.7152 * g_adj + 0.0722 * b_adj

def get_contrast_ratio(l1, l2):
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)

def rgb_to_hex(r, g, b):
    return "#{:02x}{:02x}{:02x}".format(int(r), int(g), int(b))

def process_image(image_path):
    img = cv2.imread(image_path)
    if img is None:
        print(f"Failed to load image at {image_path}")
        return []
    
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    data = pytesseract.image_to_data(img_rgb, output_type=pytesseract.Output.DICT)
    
    results = []
    crops_dir = "crops"
    if not os.path.exists(crops_dir):
        os.makedirs(crops_dir)
        
    for i in range(len(data['text'])):
        text = data['text'][i].strip()
        conf = float(data['conf'][i])
        if conf > 30 and len(text) > 0:
            x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
            
            # Avoid too small boxes
            if w < 5 or h < 5:
                continue
                
            roi = img_rgb[y:y+h, x:x+w]
            
            # Reshape ROI for k-means
            pixels = roi.reshape((-1, 3)).astype(np.float32)
            
            # Use k-means to find 2 dominant colors
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            compactness, labels, centers = cv2.kmeans(pixels, 2, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            centers = np.uint8(centers)
            
            # Assuming the background has more pixels
            counts = np.bincount(labels.flatten())
            bg_idx = np.argmax(counts)
            fg_idx = 1 - bg_idx
            
            bg_color = centers[bg_idx]
            fg_color = centers[fg_idx]
            
            lum_bg = get_luminance(*bg_color)
            lum_fg = get_luminance(*fg_color)
            
            cr = get_contrast_ratio(lum_bg, lum_fg)
            
            crop_filename = f"crop_{os.path.basename(image_path)}_{i}.png"
            crop_path = os.path.join(crops_dir, crop_filename)
            cv2.imwrite(crop_path, cv2.cvtColor(roi, cv2.COLOR_RGB2BGR))
            
            results.append({
                'source_image': os.path.basename(image_path),
                'text': text,
                'crop': crop_path,
                'fg_hex': rgb_to_hex(*fg_color),
                'bg_hex': rgb_to_hex(*bg_color),
                'contrast_ratio': cr,
                'pass_aa': cr >= 4.5,
                'pass_aaa': cr >= 7.1
            })
            
    return results

def generate_report(results, output_file="accessibility_report.html"):
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Accessibility Contrast Ratio Report</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 2rem; background: #f9fafb; color: #111827; }
            h1 { text-align: center; }
            table { width: 100%; border-collapse: collapse; margin-top: 2rem; background: white; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
            th, td { padding: 1rem; text-align: left; border-bottom: 1px solid #e5e7eb; }
            th { background-color: #f3f4f6; font-weight: 600; }
            .color-box { display: inline-block; width: 24px; height: 24px; border: 1px solid #d1d5db; vertical-align: middle; margin-right: 8px; border-radius: 4px; }
            .pass { color: #047857; font-weight: bold; }
            .fail { color: #dc2626; font-weight: bold; }
            img { max-height: 40px; }
        </style>
    </head>
    <body>
        <h1>WCAG Contrast Ratio Report</h1>
        <p>WCAG 2.1 Guidelines require a contrast ratio of at least <strong>4.5:1</strong> for normal text (AA) and <strong>7.1:1</strong> for enhanced contrast (AAA).</p>
        <table>
            <thead>
                <tr>
                    <th>Source Image</th>
                    <th>Extracted Text</th>
                    <th>Image Crop</th>
                    <th>Foreground</th>
                    <th>Background</th>
                    <th>Contrast Ratio</th>
                    <th>Expected Ratio</th>
                    <th>WCAG AA Status</th>
                </tr>
            </thead>
            <tbody>
    """
    
    for r in results:
        status_class = "pass" if r["pass_aa"] else "fail"
        status_text = "PASS" if r["pass_aa"] else "FAIL"
        
        html += f"""
                <tr>
                    <td>{r['source_image']}</td>
                    <td>{r['text']}</td>
                    <td><img src="{r['crop']}" alt="Text crop"></td>
                    <td><span class="color-box" style="background-color: {r['fg_hex']};"></span>{r['fg_hex']}</td>
                    <td><span class="color-box" style="background-color: {r['bg_hex']};"></span>{r['bg_hex']}</td>
                    <td>{r['contrast_ratio']:.2f}:1</td>
                    <td>4.5:1</td>
                    <td class="{status_class}">{status_text}</td>
                </tr>
        """
        
    html += """
            </tbody>
        </table>
    </body>
    </html>
    """
    
    with open(output_file, "w") as f:
        f.write(html)
        
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Accessibility Contrast Ratio Report from images")
    parser.add_argument("input_path", help="Path to an image file or a directory containing images")
    parser.add_argument("--output", default="accessibility_report.html", help="Path for the output HTML report")
    args = parser.parse_args()

    input_path = args.input_path
    
    image_files = []
    if os.path.isdir(input_path):
        for ext in ('*.jpeg', '*.jpg', '*.png', '*.webp'):
            image_files.extend(glob.glob(os.path.join(input_path, ext)))
            image_files.extend(glob.glob(os.path.join(input_path, ext.upper())))
    elif os.path.isfile(input_path):
        image_files.append(input_path)
    else:
        print(f"Error: {input_path} is neither a valid file nor directory.")
        exit(1)
        
    if not image_files:
        print(f"No valid image files found at {input_path}")
        exit(1)

    all_results = []
    for img_file in image_files:
        print(f"Processing {img_file}...")
        results = process_image(img_file)
        all_results.extend(results)
        
    print(f"Found {len(all_results)} total text regions.")
    generate_report(all_results, args.output)
    print(f"Report generated successfully as {args.output}")
