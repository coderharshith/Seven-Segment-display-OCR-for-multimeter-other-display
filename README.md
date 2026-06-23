# ESP32-CAM 7-Segment Display Reader

A real-time computer vision system that uses an **ESP32-CAM module** to capture images of 7-segment displays (like multimeters, voltmeters, ammeters, or any LCD/LED numeric display) and automatically reads the displayed digits using OpenCV image processing and OCR.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [How It Works](#how-it-works)
- [Hardware Requirements](#hardware-requirements)
- [ESP32-CAM Setup](#esp32-cam-setup)
- [Wiring Diagram](#wiring-diagram)
- [Software Requirements](#software-requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [How the OCR Works](#how-the-ocr-works)
- [Troubleshooting](#troubleshooting)
- [Sample Output](#sample-output)
- [License](#license)

---

## Overview

This project solves a common problem: **automatically reading numbers from a 7-segment display** without physical contact. Using an ESP32-CAM pointed at a multimeter (or any 7-segment LCD/LED display), the system:

1. Captures live images from the ESP32-CAM over Wi-Fi
2. Preprocesses and enhances the image using OpenCV
3. Segments individual digits from the display
4. Recognizes each digit using a custom 7-segment OCR engine
5. Logs all readings with timestamps to a CSV file

This is ideal for **data logging multimeter readings**, remote monitoring of industrial instruments, or any scenario where you need to digitize 7-segment display values.

---

## Features

- **Real-time capture** from ESP32-CAM over HTTP/Wi-Fi
- **Automatic image preprocessing**: grayscale conversion, noise removal, adaptive thresholding, 3x upscaling
- **Smart digit segmentation**: dynamic column-sum based splitting to handle varying display widths
- **7-segment OCR engine**: zone-based segment detection with Hamming distance fallback
- **Decimal point detection**: contour-based isolated dot detection for readings like `8.69` or `0.11`
- **Image orientation correction**: configurable rotation and flip for flexible camera mounting
- **Rolling window**: keeps only the 50 most recent images to manage disk space
- **CSV logging**: timestamped predictions logged for analysis
- **Lock-to-zeros mode**: optimized for zero-check calibration
- **Deskew correction**: handles tilted LCD screens with shear transformation

---

## How It Works

```
ESP32-CAM (Wi-Fi) --> HTTP GET /capture --> Python Script
    |
    v
  Raw Image (JPEG)
    |
    v
  Crop Display Region (configurable percentages)
    |
    v
  Rotate/Flip (if needed for orientation)
    |
    v
  3x Enlargement (INTER_CUBIC)
    |
    v
  Grayscale + Gaussian Blur + OTSU Threshold
    |
    v
  Save preprocessed image (rolling window of 50)
    |
    v
  OCR Reader watches folder for new images
    |
    v
  Column-sum digit splitting (3 digits)
    |
    v
  Per-digit zone-based segment detection (A-G)
    |
    v
  Segment map lookup + Hamming distance fallback
    |
    v
  Decimal point contour detection
    |
    v
  Final reading (e.g., "8.69") --> CSV log
```

---

## Hardware Requirements

| Component | Description |
|-----------|-------------|
| **ESP32-CAM** | Any ESP32-CAM module (AI-Thinker ESP32-CAM recommended) |
| **FTDI Programmer** | For flashing the ESP32-CAM (3.3V logic) |
| **Power Supply** | 5V power via USB or external adapter |
| **Multimeter/Display** | Any device with a 7-segment LCD or LED display |
| **Jumper Wires** | For connecting FTDI to ESP32-CAM |
| **Computer** | Python 3.10+ running the capture and OCR scripts |

---

## ESP32-CAM Setup

### Step 1: Flash the ESP32-CAM with Camera Web Server firmware

1. Download the **ESP32 Camera Web Server** example from the Arduino IDE or use the pre-built binary from [RandomNerdTutorials](https://randomnerdtutorials.com/esp32-cam-video-streaming-web-server-camera-home-assistant/)
2. Connect the FTDI programmer to the ESP32-CAM:

| FTDI Pin | ESP32-CAM Pin |
|----------|---------------|
| TX | U0R |
| RX | U0T |
| GND | GND |
| 5V | 5V |

3. **Important**: Ground GPIO0 to enter flash mode
4. Flash the firmware using Arduino IDE or esptool.py
5. **Remove GPIO0 ground** and press reset

### Step 2: Get the ESP32-CAM IP Address

1. Power on the ESP32-CAM
2. Open your router admin panel and find the ESP32-CAM IP (e.g., `172.20.10.2`)
3. Or use `nmap` or a network scanner: `nmap -sn 192.168.1.0/24`

### Step 3: Test the Camera Stream

Open a browser and navigate to:
```
http://<ESP32_IP>/capture
```

You should see a JPEG image from the camera. If this works, the setup is correct.

---

## Wiring Diagram

```
FTDI Programmer          ESP32-CAM
+-----------+            +-----------+
|        TX |----->-----| U0R       |
|        RX |-----<-----| U0T       |
|       GND |-----+-----| GND       |
|        5V |-----+-----| 5V        |
+-----------+     |     +-----------+
                  |
               (Connect during flash only)
               GND --> GPIO0

NOTES:
- During flashing: Connect GPIO0 to GND
- During normal operation: Disconnect GPIO0 from GND, press RESET
- Use 5V power supply capable of 300mA+ (camera draws significant current)
- If using a USB-to-serial adapter, ensure 3.3V logic level
```

### ESP32-CAM Pin Reference (AI-Thinker)

```
         +-----------+
         |  ESP32    |
         |   CAM     |
         |           |
    5V --| 5V    GND |-- GND
         |  U0T  U0R |-- (to FTDI TX)
   GPIO0 |           | 
         |           |
         +-----------+

GPIO0: Flash mode select (ground to flash)
IO2:   Onboard LED (active low)
IO12:  SD card (if used)
```

---

## Software Requirements

- **Python 3.10** or higher
- **pip** package manager
- **ESP32-CAM** flashed with camera web server firmware

### Python Packages

```
opencv-python >= 4.8.0
numpy >= 1.24.0
requests >= 2.31.0
```

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/esp32-7segment-reader.git
cd esp32-7segment-reader
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

Or manually:

```bash
pip install opencv-python numpy requests
```

### 3. Configure ESP32 IP Address

Edit `save_images.py` and set your ESP32-CAM IP address:

```python
ESP32_URL = "http://192.168.1.100/capture"  # Replace with your ESP32-CAM IP
```

### 4. Create Required Directories

```bash
mkdir imgs
```

The `imgs` directory will be used as a rolling buffer for captured images.

---

## Usage

### Step 1: Start the Image Capture Script

This script connects to the ESP32-CAM, captures images, preprocesses them, and saves them to the `imgs/` folder.

```bash
python save_images.py
```

**What it does:**
- Connects to ESP32-CAM via HTTP
- Captures JPEG frames
- Crops the display region
- Applies rotation/flip if configured
- Enlarges 3x for better OCR
- Converts to grayscale + binary threshold
- Saves as PNG (rolling window of 50 images)

### Step 2: Start the OCR Reader

In a **separate terminal**, start the digit recognition script:

```bash
python scratch_segment_ocr.py
```

**What it does:**
- Watches the `imgs/` folder for new images
- Segments individual digits using column-sum analysis
- Recognizes each digit using 7-segment zone detection
- Detects decimal points using contour analysis
- Appends timestamped readings to `predictions.csv`

### Step 3: Monitor Output

Readings will appear in real-time in the terminal:

```
[2026-05-22 12:50:05] Processed 2026-05-22_12-50-05.png -> Predicted: 907 (Appended to CSV)
```

The CSV file `predictions.csv` will contain:

```
Timestamp,Predicted_Value
2026-05-22 12:50:05,907
2026-05-22 12:50:06,907
2026-05-22 12:50:07,900
```

---

## Project Structure

```
esp32-7segment-reader/
|
|-- save_images.py          # Main capture script - fetches images from ESP32-CAM
|-- scratch_segment_ocr.py  # OCR engine - reads 7-segment digits from images
|
|-- scratch_inspect.py      # Utility: Inspect image dimensions and rotation
|-- scratch_find_digits.py  # Utility: Find digit candidates using contours
|-- scratch_projection.py   # Utility: Column-sum projection analysis
|-- scratch_all_shapes.py   # Utility: Analyze image shape distributions
|-- scratch_all_contours.py # Utility: List all contours in an image
|-- scratch_original_contours.py  # Utility: Contour analysis on original images
|-- scratch_search_decimal.py     # Utility: Search for decimal point contours
|
|-- imgs/                   # Rolling buffer of captured images (gitignored)
|-- digit_dataset/          # Collected digit samples for testing (gitignored)
|-- predictions.csv         # Output CSV with timestamped readings
|
|-- .gitignore
|-- README.md
|-- requirements.txt
```

### File Descriptions

| File | Purpose |
|------|---------|
| `save_images.py` | Core capture pipeline - HTTP fetch from ESP32-CAM, crop, resize, threshold, save |
| `scratch_segment_ocr.py` | Core OCR engine - digit segmentation, 7-segment decode, decimal detection, CSV logging |
| `scratch_inspect.py` | Quick utility to check image dimensions and test rotation |
| `scratch_find_digits.py` | Analyzes contours to find digit bounding boxes |
| `scratch_projection.py` | Column-sum projection to find optimal digit split points |
| `scratch_all_shapes.py` | Scans all images and reports shape distribution |
| `scratch_all_contours.py` | Lists all contours with bounding rectangles and areas |
| `scratch_original_contours.py` | Contour analysis on unprocessed (original) images |
| `scratch_search_decimal.py` | Searches for small contours that could be decimal points |

---

## Configuration

### Image Capture Settings (`save_images.py`)

```python
# ESP32-CAM URL (change to your IP)
ESP32_URL = "http://172.20.10.2/capture"

# Image orientation (for camera mounting flexibility)
ROTATION = None            # Options: "ROTATE_90_CW", "ROTATE_90_CCW", "ROTATE_180", None
FLIP_HORIZONTAL = False    # Mirror horizontally
FLIP_VERTICAL = False      # Mirror vertically

# Save location
SAVE_FOLDER = r"C:\pic\imgs"
```

### OCR Settings (`scratch_segment_ocr.py`)

```python
# Set True to force all readings to 000 (for zero-check calibration)
LOCK_TO_ZEROS = False

# Deskew factor for tilted LCD screens (0.0 to disable, typically 0.05-0.15)
DESKEW_FACTOR = 0.08

# Segment zones (normalized 0-1 coordinates for each segment A-G)
SEGMENT_ZONES = {
    'A': [0.25, 0.0, 0.75, 0.18],     # Top
    'F': [0.0, 0.1, 0.25, 0.42],      # Top-Left
    'B': [0.75, 0.1, 1.0, 0.42],      # Top-Right
    'G': [0.3, 0.42, 0.7, 0.58],      # Middle
    'E': [0.0, 0.58, 0.25, 0.9],      # Bottom-Left
    'C': [0.75, 0.58, 1.0, 0.9],      # Bottom-Right
    'D': [0.25, 0.82, 0.75, 1.0],     # Bottom
}
```

---

## How the OCR Works

### 7-Segment Display Layout

```
 AAA
F   B
F   B
 GGG
E   C
E   C
 DDD
```

### Segment Detection Algorithm

For each digit image:

1. **Bounding Box Extraction**: Find contours and build a tight bounding box around the digit
2. **Deskew**: Apply shear transformation to correct tilted LCD displays
3. **Zone Sampling**: Divide the digit into 7 zones (A-G) based on normalized coordinates
4. **Active Pixel Counting**: Calculate the fraction of white pixels in each zone
5. **Thresholding**: Compare fractions against thresholds (0.35 for most segments, 0.48 for middle segment G to reduce noise)
6. **Segment State Tuple**: Build a 7-tuple of 0/1 values representing which segments are ON
7. **Lookup**: Match against known digit patterns (e.g., `(1,1,1,1,1,1,0)` = `0`)
8. **Fallback**: If no exact match, use Hamming distance to find the closest digit

### Decimal Point Detection

- Find all contours in the digit image
- Filter for small isolated contours (area 15-600, narrow width/height)
- Check vertical position (must be in the bottom portion of the display)
- Check horizontal position (between digit 1-2 or digit 2-3)

### Segment Map with Noise Tolerance

```python
SEGMENT_MAP = {
    (1, 1, 1, 1, 1, 1, 0): '0',   # Perfect 0
    (1, 0, 0, 1, 1, 1, 0): '0',   # 0 missing right side (damaged display)
    (1, 1, 1, 1, 0, 0, 0): '0',   # 0 missing left side
    (1, 1, 1, 0, 1, 1, 0): '0',   # 0 missing bottom
    (0, 0, 1, 1, 1, 1, 0): '0',   # 0 missing top
    (1, 1, 0, 0, 1, 1, 0): '0',   # 0 missing top-right & bottom-right
    (1, 0, 1, 1, 1, 1, 0): '0',   # 0 missing top-right (B)
    # ... and so on for all digits
}
```

---

## Troubleshooting

### Camera Not Responding

- Verify ESP32-CAM IP address is correct
- Ensure both devices are on the same network
- Test `http://<ESP32_IP>/capture` in a browser
- Check that the ESP32-CAM has sufficient power (300mA+)

### Poor OCR Accuracy

- **Adjust camera position**: Ensure the display fills most of the frame
- **Adjust crop region**: Modify the crop percentages in `save_images.py`:
  ```python
  crop = img[int(h * 0.18):int(h * 0.58), int(w * 0.28):int(w * 0.90)]
  ```
- **Adjust deskew factor**: If the display is tilted, increase `DESKEW_FACTOR`
- **Check threshold values**: Increase zone thresholds if getting false positives
- **Improve lighting**: Ensure the display is evenly lit without glare

### Images Not Saving

- Check disk space
- Verify the `imgs/` directory exists
- Check file permissions

### CSV Not Updating

- Ensure `scratch_segment_ocr.py` is running
- Check that `save_images.py` is producing new images
- Verify the `imgs/` directory path matches in both scripts

### Digit Splitting Issues

The system uses column-sum projection to split digits. If digits are not being split correctly:
- Check that the display is oriented horizontally
- Ensure there's enough contrast between digits and background
- The algorithm assumes 3 digits; modify `read_display()` for more/fewer digits

---

## Sample Output

### CSV Output (`predictions.csv`)

```
Timestamp,Predicted_Value
2026-05-18 16:23:25,8.69
2026-05-18 16:23:27,825
2026-05-18 16:23:30,885
2026-05-18 16:23:32,629
2026-05-22 12:31:31,0.11
2026-05-22 12:49:18,8.3.1
2026-05-22 12:49:53,907
```

### Terminal Output

```
Monitoring folder for new images: C:\pic\imgs
CSV will append rows in format: Timestamp,Predicted_Value
Starting watcher with 50 existing files ignored.
Waiting for new images to be created...
[2026-05-22 12:50:05] Processed 2026-05-22_12-50-05.png -> Predicted: 907 (Appended to CSV)
[2026-05-22 12:50:06] Processed 2026-05-22_12-50-06.png -> Predicted: 907 (Appended to CSV)
```

---

## API Reference

### ESP32-CAM HTTP Endpoint

```
GET http://<ESP32_IP>/capture
```

Returns a JPEG image of the current camera view.

### Key Functions

#### `save_images.py`

```python
# Captures and preprocesses a single frame
response = session.get(ESP32_URL, timeout=10)
img_array = np.frombuffer(response.content, np.uint8)
img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
```

#### `scratch_segment_ocr.py`

```python
# Read a display image and return the detected value
value = read_display(img)  # Returns string like "8.69", "000", "513"

# Decode a single digit image
digit = decode_digit(digit_img)  # Returns single character: "0"-"9" or " "
```

---

## Advanced Usage

### Custom Display Types

For displays with more or fewer than 3 digits, modify the `read_display()` function in `scratch_segment_ocr.py`:

```python
# For 4-digit displays, add another split:
split3 = int(w * 0.82)
digit4_img = img[:, split3:]

# Decode all 4 digits
d1 = decode_digit(digit1_img)
d2 = decode_digit(digit2_img)
d3 = decode_digit(digit3_img)
d4 = decode_digit(digit4_img)
```

### Network Configuration

If your ESP32-CAM is on a different subnet, ensure routing is configured:

```bash
# Windows
route add 192.168.1.0 mask 255.255.255.0 <your_gateway>

# Linux
sudo route add -net 192.168.1.0/24 gw <your_gateway>
```

### Batch Processing

To process existing images without the ESP32-CAM:

```python
import cv2
from scratch_segment_ocr import read_display

img = cv2.imread("path/to/image.png", cv2.IMREAD_GRAYSCALE)
result = read_display(img)
print(f"Detected: {result}")
```

---

## Dependencies

```
opencv-python>=4.8.0    # Computer vision and image processing
numpy>=1.24.0           # Numerical array operations
requests>=2.31.0        # HTTP client for ESP32-CAM communication
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## License

This project is open source. Feel free to modify and distribute.

---

## Acknowledgments

- ESP32-CAM community for camera web server firmware
- OpenCV documentation for image processing techniques
- 7-segment display OCR approach inspired by classical computer vision methods

---

## Contact

For questions or issues, please open an issue on the GitHub repository.
