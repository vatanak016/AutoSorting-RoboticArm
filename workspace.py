"""Turns camera pixels into cm on the workspace, and checks the no-go zones."""
import math
import cv2, numpy as np
import config as c
H, D = c.WORK_W / 2, c.WORK_D

class Workspace:
    """Pixel-to-cm map for ONE viewpoint, from marks [[u, v, x cm, y cm], ...]."""
    def __init__(self, marks):
        if len(marks) < 4: raise ValueError("This view needs at least 4 marks")
        m = np.float32(marks)
        board = np.ascontiguousarray(m[:, 2:])
        self.M, _ = cv2.findHomography(np.ascontiguousarray(m[:, :2]), board)
        self.hull = cv2.convexHull(board)
        if self.M is not None: self.Minv = np.linalg.inv(self.M)
        if self.M is None or cv2.contourArea(self.hull) < 12: raise ValueError("Marks too close together or in a line")
        self.error = max(math.dist(self.cm(u, v), (x, y)) for u, v, x, y in marks)
    def cm(self, u, v):
        p = cv2.perspectiveTransform(np.float32([[[u, v]]]), self.M)[0, 0]
        return float(p[0]), float(p[1])
    def pixel(self, x, y):
        """Where a board point (cm) shows up in this view's picture."""
        p = cv2.perspectiveTransform(np.float32([[[x, y]]]), self.Minv)[0, 0]
        return float(p[0]), float(p[1])
    def covers(self, x, y):
        return cv2.pointPolygonTest(self.hull, (x, y), True) >= -3.0   # marks sit near the picture edges, so 3 cm past them is still in view

def why_not(x, y):
    """Reason a cube centered at (x, y) cm is not allowed, or None if it is fine."""
    edge = 0.3     # cubes in the outer boxes can read a bit past the box center, so only the board edge counts
    if abs(x) > H - edge or y < edge or y > D - edge: return "outside workspace"
    # distance from arm center to the closest part of a cube lying square to the board
    dx, dy = x - c.ARM_CENTER[0], y - c.ARM_CENTER[1]
    gap = math.hypot(max(abs(dx) - c.CUBE/2, 0), max(abs(dy) - c.CUBE/2, 0))
    if gap < c.NO_GO_RADIUS + c.CLEARANCE: return "in no-go circle"
    col = int((x + H) // (c.WORK_W / c.GRID_COLS)) + 1
    row = int(y // (c.WORK_D / c.GRID_ROWS)) + 1
    if (col, row) in c.NO_CUBE_BOXES: return "in crossed-out box"
    ex, ed = c.ELECTRONICS
    if x + c.CUBE/2 > ex - c.ELECTRONICS_GAP and y - c.CUBE/2 < ed + c.ELECTRONICS_GAP:
        return "in electronics area"
    return None
