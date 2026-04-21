"""
download_tracker_model.py
Run this once before word_tree.py to download the MediaPipe hand tracking model.
Requires internet access.
"""

import urllib.request
import os
import sys

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task"
)

if os.path.exists(MODEL_PATH):
    print(f"Model already exists at: {MODEL_PATH}")
    sys.exit(0)

print("Downloading hand_landmarker.task (~1 MB) ...")
try:
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    print(f"Saved to: {MODEL_PATH}")
except Exception as e:
    print(f"Download failed: {e}")
    print("\nManual download:")
    print(f"  URL: {MODEL_URL}")
    print(f"  Save as: {MODEL_PATH}")
    sys.exit(1)