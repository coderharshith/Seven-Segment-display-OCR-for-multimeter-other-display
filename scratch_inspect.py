import cv2
import os

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
print(f"Total files: {len(files)}")
if files:
    sample_file = os.path.join(img_dir, files[0])
    img = cv2.imread(sample_file)
    print(f"Sample file: {files[0]}")
    print(f"Image shape: {img.shape}")
    # Let's save a couple of rotated versions to see which one is correct
    # We will rotate 90 degrees clockwise and counter-clockwise
    rot_cw = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    rot_ccw = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    print(f"Rotated CW shape: {rot_cw.shape}")
    print(f"Rotated CCW shape: {rot_ccw.shape}")
