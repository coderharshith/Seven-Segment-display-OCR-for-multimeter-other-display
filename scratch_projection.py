import cv2
import os
import numpy as np

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
if files:
    sample_path = os.path.join(img_dir, files[0])
    img = cv2.imread(sample_path, cv2.IMREAD_GRAYSCALE)
    
    print(f"Original shape: {img.shape}")
    
    # Let's check vertical projection (sum along columns) for Original, CW, CCW
    for name, rot_img in [
        ("Original", img),
        ("CW", cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)),
        ("CCW", cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE))
    ]:
        h, w = rot_img.shape
        col_sums = np.sum(rot_img, axis=0) / 255.0
        # Smooth the projection profile
        col_sums_smooth = np.convolve(col_sums, np.ones(5)/5.0, mode='same')
        
        # Let's count how many times it goes above a threshold (e.g. 10% of height)
        threshold = 0.1 * h
        above_threshold = col_sums_smooth > threshold
        
        # Find transitions
        transitions = np.diff(above_threshold.astype(int))
        num_peaks = np.sum(transitions == 1)
        
        print(f"{name}: shape={rot_img.shape}, active_columns_fraction={np.mean(above_threshold):.2f}, estimated_peaks={num_peaks}")
