import cv2
import os
from collections import Counter

img_dir = r"C:\pic\imgs"
files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
shapes = []
for file in files:
    path = os.path.join(img_dir, file)
    img = cv2.imread(path)
    if img is not None:
        shapes.append(img.shape)

print(f"Total images: {len(shapes)}")
print(f"Shape distributions: {Counter(shapes)}")
