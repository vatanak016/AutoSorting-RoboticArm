"""Live color test. Shows the camera with a box around every cube it finds.
Keys (click the video window first):
  s = save test.jpg    m = show the color masks    q = quit
Click on the picture to print the HSV color at that point (use it to tune COLORS in config.py).
Servo power can stay OFF. The arm does not move."""
import cv2, numpy as np
import config as c
from vision import Camera, draw, find_cubes

cam = Camera()
input("Point the camera at the board, then press Enter (this locks focus and color).")
cam.lock()
hsv = None
def click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN and hsv is not None:
        if show_masks: return
        h, s, v = hsv[y, x]
        print(f"HSV at ({x}, {y}): H={h} S={s} V={v}")
cv2.namedWindow("color test"); cv2.setMouseCallback("color test", click)
show_masks, last = False, None
while True:
    img = cam.photo()
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    cubes = find_cubes(img)
    names = sorted(f[0] for f in cubes)
    if names != last:
        print("Cubes:", ", ".join("%s at (%.0f, %.0f)" % f[:3] for f in cubes) or "none")
        last = names
    if show_masks:                    # white = pixels that count as that color
        rows = []
        for color, ranges in c.COLORS.items():
            m = np.zeros(hsv.shape[:2], np.uint8)
            for lo, hi in ranges: m |= cv2.inRange(hsv, np.array(lo), np.array(hi))
            m = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
            cv2.putText(m, color, (20, 60), 0, 2, (0, 0, 255), 4)
            rows.append(m)
        view = np.hstack(rows)
        view = cv2.resize(view, (view.shape[1] // 2, view.shape[0] // 2))
    else:
        view = draw(img.copy(), cubes)
    cv2.imshow("color test", view)
    key = cv2.waitKey(30) & 0xFF
    if key == ord("q"): break
    if key == ord("m"): show_masks = not show_masks
    if key == ord("s"): cv2.imwrite("test.jpg", draw(img.copy(), cubes)); print("Saved test.jpg")
cv2.destroyAllWindows()
