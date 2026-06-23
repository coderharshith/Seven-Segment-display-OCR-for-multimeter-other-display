import cv2
import os

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
if files:
    sample_path = os.path.join(img_dir, files[0])
    img = cv2.imread(sample_path, cv2.IMREAD_GRAYSCALE)
    contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    print(f"File: {files[0]}")
    print(f"Total contours: {len(contours)}")
    for idx, cnt in enumerate(contours):
        x, y, w, h = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)
        print(f"  [{idx}]: x={x}, y={y}, w={w}, h={h}, area={area:.1f}")
