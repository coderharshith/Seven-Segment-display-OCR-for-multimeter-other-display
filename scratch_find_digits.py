import cv2
import os
import numpy as np

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
if files:
    sample_path = os.path.join(img_dir, files[0])
    img = cv2.imread(sample_path, cv2.IMREAD_GRAYSCALE)
    
    print(f"Analyzing {files[0]}...")
    
    for rotation_name, rot_img in [
        ("CW", cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)),
        ("CCW", cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE))
    ]:
        print(f"\n--- Rotation: {rotation_name} (Shape: {rot_img.shape}) ---")
        # Find contours
        contours, _ = cv2.findContours(rot_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        print(f"Number of contours: {len(contours)}")
        
        # Filter contours by area and aspect ratio
        digit_candidates = []
        for i, cnt in enumerate(contours):
            x, y, w, h = cv2.boundingRect(cnt)
            area = cv2.contourArea(cnt)
            aspect_ratio = h / float(w) if w > 0 else 0
            if area > 100 and h > 20:
                digit_candidates.append((x, y, w, h, area, aspect_ratio))
                
        # Sort by x coordinate
        digit_candidates = sorted(digit_candidates, key=lambda x: x[0])
        print(f"Digit candidates (sorted by X):")
        for idx, (x, y, w, h, area, aspect_ratio) in enumerate(digit_candidates):
            print(f"  [{idx}]: x={x}, y={y}, w={w}, h={h}, area={area:.1f}, aspect_ratio={aspect_ratio:.2f}")
