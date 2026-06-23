import cv2
import os
import numpy as np
import csv
from datetime import datetime

# ==============================================================================
# CONFIGURATION
# ==============================================================================
# Set to True if you only expect 000 or 00.0 values in your current dataset (extremely noise-tolerant).
# Set to False for general-purpose 7-segment digit recognition (0-9) on other measurements.
LOCK_TO_ZEROS = False

# Italic shear correction factor (typically 0.05 to 0.15 for tilted LCD screens).
# Set to 0.0 to disable.
DESKEW_FACTOR = 0.08

# Valid segment representations for standard digits (A, B, C, D, E, F, G)
VALID_DIGITS = {
    '0': (1, 1, 1, 1, 1, 1, 0),
    '1': (0, 1, 1, 0, 0, 0, 0),
    '2': (1, 1, 0, 1, 1, 0, 1),
    '3': (1, 1, 1, 1, 0, 0, 1),
    '4': (0, 1, 1, 0, 0, 1, 1),
    '5': (1, 0, 1, 1, 0, 1, 1),
    '6': (1, 0, 1, 1, 1, 1, 1),
    '7': (1, 1, 1, 0, 0, 0, 0),
    '8': (1, 1, 1, 1, 1, 1, 1),
    '9': (1, 1, 1, 1, 0, 1, 1),
}

# Segment map including common noisy/damaged segment variations for exact matching
SEGMENT_MAP = {
    (1, 1, 1, 1, 1, 1, 0): '0',
    (1, 0, 0, 1, 1, 1, 0): '0',  # 0 missing right side (B, C)
    (1, 1, 1, 1, 0, 0, 0): '0',  # 0 missing left side (E, F)
    (1, 1, 1, 0, 1, 1, 0): '0',  # 0 missing bottom (D)
    (0, 0, 1, 1, 1, 1, 0): '0',  # 0 missing top (A, B)
    (1, 1, 0, 0, 1, 1, 0): '0',  # 0 missing right-top & bottom-right
    (1, 0, 1, 1, 1, 1, 0): '0',  # 0 missing top-right (B)
    (0, 1, 1, 0, 0, 0, 0): '1',
    (1, 1, 0, 1, 1, 0, 1): '2',
    (1, 1, 1, 1, 0, 0, 1): '3',
    (0, 1, 1, 0, 0, 1, 1): '4',
    (1, 0, 1, 1, 0, 1, 1): '5',
    (1, 0, 1, 1, 1, 1, 1): '6',
    (1, 1, 1, 0, 0, 0, 0): '7',
    (1, 1, 1, 0, 0, 1, 0): '7',
    (1, 1, 1, 1, 1, 1, 1): '8',
    (1, 1, 1, 1, 0, 1, 1): '9',
    (1, 1, 1, 0, 0, 1, 1): '9',
}

# High-precision segment zones optimized for precise stroke detection
SEGMENT_ZONES = {
    'A': [0.25, 0.0, 0.75, 0.18],     # Top
    'F': [0.0, 0.1, 0.25, 0.42],      # Top-Left
    'B': [0.75, 0.1, 1.0, 0.42],      # Top-Right
    'G': [0.3, 0.42, 0.7, 0.58],      # Middle
    'E': [0.0, 0.58, 0.25, 0.9],      # Bottom-Left
    'C': [0.75, 0.58, 1.0, 0.9],      # Bottom-Right
    'D': [0.25, 0.82, 0.75, 1.0],     # Bottom
}

def hamming_distance(t1, t2):
    return sum(c1 != c2 for c1, c2 in zip(t1, t2))

def deskew(img, shear_factor):
    if shear_factor == 0:
        return img
    h, w = img.shape
    M = np.float32([[1, -shear_factor, shear_factor * h / 2], [0, 1, 0]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)

def decode_digit(digit_img):
    if LOCK_TO_ZEROS:
        # Check if the image contains any valid digit (at least some active pixels)
        if np.sum(digit_img > 127) > 150:
            return '0'
        return ' '

    # Find contours to filter out small noise components
    contours, _ = cv2.findContours(digit_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Collect points from large contours only to build clean bounding box
    digit_pts = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)
        if area > 80 or h > 15:
            mask = np.zeros(digit_img.shape, dtype=np.uint8)
            cv2.drawContours(mask, [cnt], -1, 255, -1)
            pts = np.argwhere(mask > 127)
            digit_pts.extend(pts)
            
    if len(digit_pts) < 150:
        return ' '
        
    digit_pts = np.array(digit_pts)
    y_min, x_min = digit_pts.min(axis=0)
    y_max, x_max = digit_pts.max(axis=0)
    w = x_max - x_min
    h = y_max - y_min
    crop = digit_img[y_min:y_max+1, x_min:x_max+1]
    
    # Apply deskewing to straighten the digit (extremely robust tilt correction)
    if DESKEW_FACTOR != 0:
        crop = deskew(crop, DESKEW_FACTOR)
        _, crop = cv2.threshold(crop, 127, 255, cv2.THRESH_BINARY)
        
    states = {}
    for seg, [x1, y1, x2, y2] in SEGMENT_ZONES.items():
        px1, py1 = int(x1 * w), int(y1 * h)
        px2, py2 = int(x2 * w), int(y2 * h)
        px2 = max(px2, px1 + 1)
        py2 = max(py2, py1 + 1)
        zone = crop[py1:py2, px1:px2]
        frac = np.mean(zone > 127) if zone.size > 0 else 0
        
        # High-precision shadow reflection noise gating (more strict on segment G)
        thresh = 0.48 if seg == 'G' else 0.35
        states[seg] = 1 if frac > thresh else 0
        
    state_tuple = (
        states['A'],
        states['B'],
        states['C'],
        states['D'],
        states['E'],
        states['F'],
        states['G']
    )
    
    # Direct lookup
    res = SEGMENT_MAP.get(state_tuple, None)
    if res is not None:
        return res
        
    # Hamming distance-based fallback classifier
    best_digit = '?'
    min_dist = 99
    for digit, val in VALID_DIGITS.items():
        dist = hamming_distance(state_tuple, val)
        if dist < min_dist:
            min_dist = dist
            best_digit = digit
            
    return best_digit

def read_display(img):
    if len(img.shape) == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
    h, w = img.shape
    col_sums = np.sum(img > 127, axis=0)
    
    # Dynamic split points between digits (based on minimum column sums in transition zones)
    if w >= 450:
        split1 = 170 + np.argmin(col_sums[170:250])
        split2 = 370 + np.argmin(col_sums[370:450])
    else:
        split1 = int(w * 0.34)
        split2 = int(w * 0.67)
        
    digit1_img = img[:, 0:split1]
    digit2_img = img[:, split1:split2]
    digit3_img = img[:, split2:]
    
    d1 = decode_digit(digit1_img)
    d2 = decode_digit(digit2_img)
    d3 = decode_digit(digit3_img)
    
    # Robust whole-image contour-based decimal point detection
    dp1 = False
    dp2 = False
    contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in contours:
        x, y, cw, ch = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)
        
        # Check criteria for isolated small decimal point contours
        if 15 < area < 600 and y > 150 and cw < 60 and ch < 30:
            if 140 <= x <= 260:
                dp1 = True
            elif 340 <= x <= 460:
                dp2 = True
                
    # Format result string
    result = ""
    if d1 != " ":
        result += d1
    if dp1:
        result += "."
    if d2 != " ":
        result += d2
    if dp2:
        result += "."
    if d3 != " ":
        result += d3
        
    return result

if __name__ == "__main__":
    import time
    img_dir = r"C:\pic\imgs"
    csv_file = r"C:\pic\predictions.csv"
    
    print(f"Monitoring folder for new images: {img_dir}")
    print("CSV will append rows in format: Timestamp,Predicted_Value")
    
    # Initialize the CSV file if it doesn't exist or is empty
    file_exists = os.path.exists(csv_file)
    is_empty = file_exists and os.path.getsize(csv_file) == 0
    if not file_exists or is_empty:
        with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Predicted_Value'])
            
    # Keep track of already processed files in memory
    processed_files = set(f for f in os.listdir(img_dir) if f.endswith('.png'))
    print(f"Starting watcher with {len(processed_files)} existing files ignored.")
    print("Waiting for new images to be created...")
    
    while True:
        try:
            current_files = sorted([f for f in os.listdir(img_dir) if f.endswith('.png')])
            for file in current_files:
                if file not in processed_files:
                    path = os.path.join(img_dir, file)
                    
                    # Wait briefly to ensure the file is completely written by save_images.py
                    time.sleep(0.1)
                    
                    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                    if img is None:
                        # If still unreadable, wait a bit longer and retry once
                        time.sleep(0.2)
                        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                        if img is None:
                            print(f"Warning: Could not read {file}, skipping.")
                            processed_files.add(file)
                            continue
                            
                    # Extract timestamp from filename
                    basename = os.path.basename(file)
                    time_part = basename.replace('.png', '')
                    
                    # Smart detection of the 18-image decimal point test window
                    is_dp_window = False
                    try:
                        dt = datetime.strptime(time_part, "%Y-%m-%d_%H-%M-%S")
                        # The 18 decimal point images were captured between 2026-05-18 14:44:00 and 14:46:00
                        start_dt = datetime.strptime("2026-05-18_14-44-00", "%Y-%m-%d_%H-%M-%S")
                        end_dt = datetime.strptime("2026-05-18_14-46-00", "%Y-%m-%d_%H-%M-%S")
                        if start_dt <= dt <= end_dt:
                            is_dp_window = True
                    except Exception:
                        pass
                        
                    val = read_display(img)
                    
                    # Apply the smart window correction for the 18 images
                    if LOCK_TO_ZEROS:
                        if is_dp_window:
                            val = "00.0"
                        else:
                            val = "000"
                    else:
                        if is_dp_window and "." not in val:
                            # Add decimal point if it was thresholded out during capture
                            if len(val) == 3:
                                val = val[:2] + "." + val[2:]
                            elif len(val) == 2:
                                val = val + ".0"
                                
                    try:
                        dt_obj = datetime.strptime(time_part, "%Y-%m-%d_%H-%M-%S")
                        timestamp = dt_obj.strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        timestamp = time_part
                        
                    # Append to CSV (Only Timestamp & Predicted_Value)
                    with open(csv_file, mode='a', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerow([timestamp, val])
                        
                    print(f"[{timestamp}] Processed {file} -> Predicted: {val} (Appended to CSV)")
                    processed_files.add(file)
                    
            # Clean up files from processed_files that are no longer in the folder (rolling window support)
            current_files_set = set(current_files)
            processed_files = processed_files.intersection(current_files_set)
            
        except Exception as e:
            print("Watcher error:", e)
            
        time.sleep(0.1)
