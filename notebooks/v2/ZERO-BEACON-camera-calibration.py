# ZERO-BEACON camera calibration (Colab)
# Upload a ZIP containing 20-30 photos of the SAME printed chessboard.
# Run in Colab: change BOARD_COLS/ROWS to number of INTERNAL intersections.
import cv2, numpy as np, json, io
from PIL import Image, ImageOps
from zipfile import ZipFile
from pathlib import Path
from google.colab import files

BOARD_COLS, BOARD_ROWS = 9, 6
SQUARE_M = 0.025
MAX_EDGE = 1600  # 1920 for video, same mode as video extraction
FISHEYE = False
assert BOARD_COLS > 2 and BOARD_ROWS > 2 and SQUARE_M > 0
uploaded = files.upload()
if len(uploaded) != 1:
    raise ValueError("Upload one ZIP")
obj = np.zeros((BOARD_COLS * BOARD_ROWS, 3), np.float32)
obj[:, :2] = np.mgrid[0:BOARD_COLS, 0:BOARD_ROWS].T.reshape(-1, 2) * SQUARE_M
object_points, image_points, names = [], [], []
size = None
with ZipFile(io.BytesIO(next(iter(uploaded.values())))) as archive:
    for name in sorted(archive.namelist()):
        if not name.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        with Image.open(io.BytesIO(archive.read(name))) as im:
            rgb = np.array(ImageOps.exif_transpose(im).convert("RGB"))
        h, w = rgb.shape[:2]
        if w < h:
            raise ValueError(f"{name}: landscape images only")
        scale = min(1.0, MAX_EDGE / max(w,h))
        target = (round(w*scale), round(h*scale))
        if size is None:
            size = target
        if target != size:
            raise ValueError(f"{name}: inconsistent prepared size")
        gray = cv2.cvtColor(cv2.resize(rgb, size, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        ok, corners = cv2.findChessboardCornersSB(gray, (BOARD_COLS, BOARD_ROWS))
        if ok:
            object_points.append(obj.copy())
            image_points.append(corners.astype(np.float32))
            names.append(name)
        else:
            print("not detected:", name)
if len(names) < 15:
    raise ValueError("Need at least 15 successful varied board photos")
if FISHEYE:
    rms, K, D, rv, tv = cv2.fisheye.calibrate(
        [p.reshape(1,-1,3).astype(np.float64) for p in object_points],
        [p.reshape(1,-1,2).astype(np.float64) for p in image_points],
        size, np.eye(3), np.zeros((4,1)), flags=cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC | cv2.fisheye.CALIB_FIX_SKEW)
    coeff = D.ravel()[:4]
    model = "OPENCV_FISHEYE"
else:
    rms, K, D, rv, tv = cv2.calibrateCamera(object_points, image_points, size, None, None, flags=cv2.CALIB_FIX_K3)
    coeff = D.ravel()[:4]
    model = "OPENCV"
params = [float(K[0,0]),float(K[1,1]),float(K[0,2]),float(K[1,2]),*map(float,coeff)]
if not np.isfinite(params).all() or min(params[:2]) <= 0:
    raise ValueError("Invalid intrinsics")
data = dict(model=model,width=size[0],height=size[1],params=params,rms_px=float(rms),detected_images=len(names))
print(json.dumps(data, indent=2))
if rms > 1:
    print("WARNING: RMS > 1 px; inspect board detections, coverage, target projection and repeat calibration.")
Path("camera_calibration.json").write_text(json.dumps(data,indent=2),encoding="utf8")
files.download("camera_calibration.json")
