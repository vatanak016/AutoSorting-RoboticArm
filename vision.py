"""Camera and color detection."""
import cv2, numpy as np
import config as c

class Camera:
    def __init__(self):
        from picamera2 import Picamera2
        self.cam = Picamera2()
        # Same settings as our working camera.py: BGR888, then swap red and blue
        # raw 2304x1296 = whole sensor, so the picture is as wide as the camera can see
        try:
            cfg = self.cam.create_preview_configuration(main={"size": c.IMAGE_SIZE, "format": "BGR888"},
                                                        raw={"size": (2304, 1296)}, buffer_count=1)
            self.cam.configure(cfg)
        except Exception:
            self.cam.configure(self.cam.create_preview_configuration(
                main={"size": c.IMAGE_SIZE, "format": "BGR888"}, buffer_count=1))
        self.cam.start()
        self.locked = False
    def lock(self):
        """Call once, when looking at the board: stops focus and color from drifting."""
        import time
        if self.locked: return
        self.cam.autofocus_cycle()
        time.sleep(2)
        m = self.cam.capture_metadata()             # lock focus and color so they don't drift
        self.cam.set_controls({"AfMode": 0, "LensPosition": m["LensPosition"],
            "AeEnable": False, "ExposureTime": m["ExposureTime"], "AnalogueGain": m["AnalogueGain"],
            "AwbEnable": False, "ColourGains": m["ColourGains"]})
        time.sleep(0.5)
        self.locked = True
    def photo(self):
        for _ in range(3): img = self.cam.capture_array("main")   # skip old frames
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        if c.CAMERA_UPSIDE_DOWN: img = cv2.flip(img, -1)
        return img

def find_cubes(img):
    """Return [(color, x, y, area)], biggest first.
    Our cubes have white stripes, so one cube can look like several colored pieces.
    Pieces of the same color that are close together are joined into one cube."""
    hsv = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2HSV)
    small, join, found = np.ones((5, 5), np.uint8), np.ones((c.JOIN_GAP, c.JOIN_GAP), np.uint8), []
    for color, ranges in c.COLORS.items():
        mask = np.zeros(hsv.shape[:2], np.uint8)
        for lo, hi in ranges:
            mask |= cv2.inRange(hsv, np.array(lo), np.array(hi))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, small)      # remove specks
        groups = cv2.dilate(mask, join)                           # grow pieces until they touch
        n, labels = cv2.connectedComponents(groups)
        for g in range(1, n):
            piece = mask & (labels == g).astype(np.uint8) * 255   # the real colored pixels of this group
            area = cv2.countNonZero(piece)
            if not c.MIN_AREA < area < c.MAX_AREA: continue
            pts = cv2.findNonZero(piece)
            bx, by, bw, bh = cv2.boundingRect(pts)
            at_edge = bx <= 1 or by <= 1 or bx+bw >= img.shape[1]-1 or by+bh >= img.shape[0]-1
            (x, y), (w, h), _ = cv2.minAreaRect(pts)
            ratio = max(w, h) / max(min(w, h), 1)
            # A cube touching the picture edge is kept only if it still looks almost square,
            # i.e. most of it is visible (center off by at most about 0.5 cm)
            if at_edge and ratio > c.EDGE_MAX_RATIO: continue
            if ratio > 2.0 or area / (w * h) < 0.45: continue     # not cube-shaped
            found.append((color, float(x), float(y), float(area)))
    return sorted(found, key=lambda f: -f[3])

def draw(img, cubes):
    for color, x, y, area in cubes:
        box = {"red": (0, 0, 255), "green": (0, 255, 0), "blue": (255, 0, 0)}.get(color, (255, 255, 255))
        cv2.circle(img, (int(x), int(y)), 6, box, 2)
        cv2.putText(img, f"{color} {int(area)}", (int(x) + 10, int(y)), 0, 0.5, box, 2)
    return img
