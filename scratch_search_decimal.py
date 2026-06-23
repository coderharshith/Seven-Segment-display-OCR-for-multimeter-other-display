import cv2
import os

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
print(f"Total files: {len(files)}")

for file in files[:10]:
    sample_path = os.path.join(img_dir, file)
    img = cv2.imread(sample_path, cv2.IMREAD_GRAYSCALE)
    contours, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    large_contours = [cnt for cnt in contours if cv2.contourArea(cnt) > 500]
    small_contours = [cnt for cnt in contours if 20 < cv2.contourArea(cnt) <= 500]
    
    print(f"File: {file} - Large contours: {len(large_contours)}, Small contours: {len(small_contours)}")
    if small_contours:
        print("  Small contours:")
        for idx, cnt in enumerate(small_contours):
            x, y, w, h = cv2.boundingRect(cnt)
            print(f"    [{idx}]: x={x}, y={y}, w={w}, h={h}, area={cv2.contourArea(cnt)}")
