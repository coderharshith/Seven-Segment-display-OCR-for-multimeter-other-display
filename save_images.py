import requests
import time
import os
from datetime import datetime
import cv2
import numpy as np

# ==========================================
# ESP32 IMAGE URL
# ==========================================
ESP32_URL = "http://172.20.10.2/capture"

# ==========================================
# IMAGE ORIENTATION (ROTATION & FLIP CONFIG)
# ==========================================
# Configure rotation: "ROTATE_90_CW", "ROTATE_90_CCW", "ROTATE_180", or None
ROTATION = None
# Configure flip mirroring: True/False
FLIP_HORIZONTAL = False
FLIP_VERTICAL = False

# ==========================================
# SAVE FOLDER
# ==========================================
SAVE_FOLDER = r"C:\pic\imgs"

os.makedirs(SAVE_FOLDER, exist_ok=True)

# Initial cleanup: delete all old PNG images
print("Cleaning up old images in the folder...")
for f in os.listdir(SAVE_FOLDER):
    if f.endswith(".png"):
        try:
            os.remove(os.path.join(SAVE_FOLDER, f))
        except Exception as e:
            print(f"Error removing {f}: {e}")

# Keep track of saved files in-memory to avoid heavy disk-I/O scans
saved_files = []

# Use an HTTP Keep-Alive Session to reuse the TCP connection (extremely fast!)
session = requests.Session()

print("Saving clear 7-segment images (rolling window of max 50)...")

while True:

    try:

        # GET IMAGE
        response = session.get(ESP32_URL, timeout=10)

        if response.status_code == 200:

            # IMAGE BYTES -> IMAGE
            img_array = np.frombuffer(response.content, np.uint8)

            # READ IMAGE
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

            # ==========================================
            # CROP ONLY DISPLAY AREA
            # ==========================================
            h, w = img.shape[:2]

            crop = img[
                int(h * 0.18):int(h * 0.58),
                int(w * 0.28):int(w * 0.90)
            ]

            # ==========================================
            # ROTATION & FLIP (UPRIGHT CORRECTION ON CROP)
            # ==========================================
            if ROTATION == "ROTATE_90_CW":
                crop = cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)
            elif ROTATION == "ROTATE_90_CCW":
                crop = cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE)
            elif ROTATION == "ROTATE_180":
                crop = cv2.rotate(crop, cv2.ROTATE_180)

            if FLIP_HORIZONTAL and FLIP_VERTICAL:
                crop = cv2.flip(crop, -1)
            elif FLIP_HORIZONTAL:
                crop = cv2.flip(crop, 1)
            elif FLIP_VERTICAL:
                crop = cv2.flip(crop, 0)

            # ==========================================
            # ENLARGE
            # ==========================================
            crop = cv2.resize(
                crop,
                None,
                fx=3,
                fy=3,
                interpolation=cv2.INTER_CUBIC
            )

            # ==========================================
            # GRAYSCALE
            # ==========================================
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

            # ==========================================
            # LIGHT NOISE REMOVAL
            # ==========================================
            gray = cv2.GaussianBlur(gray, (3, 3), 0)

            # ==========================================
            # OTSU ADAPTIVE THRESHOLD (Auto-adjusts to preserve faint decimal points)
            # ==========================================
            _, bw = cv2.threshold(
                gray,
                0,
                255,
                cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )

            # ==========================================
            # SAVE IMAGE
            # ==========================================
            current_time = datetime.now().strftime(
                "%Y-%m-%d_%H-%M-%S"
            )

            filename = os.path.join(
                SAVE_FOLDER,
                f"{current_time}.png"
            )

            cv2.imwrite(filename, bw)

            print("Saved:", filename)

            # Keep only the 50 most recent images using in-memory list (no disk-I/O contention!)
            saved_files.append(filename)
            while len(saved_files) > 50:
                oldest_file = saved_files.pop(0)
                if os.path.exists(oldest_file):
                    try:
                        os.remove(oldest_file)
                        print("Deleted oldest image:", os.path.basename(oldest_file))
                    except Exception as e:
                        print("Error deleting oldest image:", os.path.basename(oldest_file), e)

        else:
            print("Failed")

    except Exception as e:
        print("Error:", e)

    time.sleep(0.01)