"""Saved poses, and the map from camera pixel to arm position."""
import json, os
import cv2, numpy as np
import config as c
from workspace import why_not
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration.json")
ARM = [j for j in c.JOINTS if j != "gripper"]   # base, shoulder, elbow, wrist (+ rotate if used)
NEEDED = ["carry", "bin_red", "bin_green", "bin_blue"]

def load():
    if os.path.exists(FILE):
        with open(FILE) as f: return json.load(f)
    return {"poses": {}, "gripper": {}, "spots": [], "views": {}}

def save(d):
    with open(FILE, "w") as f: json.dump(d, f, indent=1)

def missing(d):
    m = [p for p in NEEDED if p not in d["poses"]]
    m += [g for g in ("open", "closed") if g not in d["gripper"]]
    if not d["views"]: m.append("at least one view")
    m += [f"marks for {k} (4 or more)" for k, v in d["views"].items() if len(v["marks"]) < 4]
    if len(d["spots"]) < 9: m.append(f"{9 - len(d['spots'])} more spots")
    return m

class Mapper:
    """Turns a cube's position (cm) into servo pulses, from the taught spots.
    base/shoulder/elbow/wrist: a smooth curve in angle and distance from the arm, plus a
    correction so every taught spot is hit EXACTLY (taught spots can use different arm shapes).
    rotate: copied from the nearest taught spot (by angle) and turned along with the base.
    A square cube looks the same after a 90 degree twist, so spots may differ by 90 degrees."""
    MOVE = [j for j in ARM if j != "rotate"]
    def __init__(self, spots):
        self.spots = spots
        self.pts = np.array([s["cm"] for s in spots], float)
        A = self._terms(self.pts)
        if np.linalg.matrix_rank(A, tol=0.05) < 6: raise ValueError("Spread the spots out more")
        self.fit, self.res = {}, {}
        for pose in ("above", "grab"):
            Y = np.array([[s[pose][j] for j in self.MOVE] for s in spots], float)
            self.fit[pose] = np.linalg.lstsq(A, Y, rcond=None)[0]
            self.res[pose] = Y - A @ self.fit[pose]          # what the curve misses at each spot
        # how much rotate changes per unit of base (about +1 or -1), from pairs of nearby spots
        ratios = []
        if "rotate" in ARM:
            for i in range(len(spots)):
                for k in range(i + 1, len(spots)):
                    for pose in ("above", "grab"):
                        db = spots[k][pose]["base"] - spots[i][pose]["base"]
                        if 100 <= abs(db) <= 500:
                            ratios.append((spots[k][pose]["rotate"] - spots[i][pose]["rotate"]) / db)
        self.k = float(np.median(ratios)) if ratios else 0.0
        self.hull = cv2.convexHull(self.pts.astype(np.float32))
        # error = how far the smooth curve is from the taught spots before the exact correction.
        # Big = spots taught with very different arm shapes, so in-between moves are less certain.
        self.error = float(max(np.abs(r).max() for r in self.res.values()))
    def _terms(self, p):
        x, y = np.atleast_2d(p).T
        x, y = x - c.ARM_CENTER[0], y - c.ARM_CENTER[1]     # measured from the arm's turning center
        a, r = np.arctan2(x, y), (np.hypot(x, y) - 17) / 6
        return np.stack([np.ones_like(a), a, r, a * a, a * r, r * r], 1)
    def _angle(self, x, y):
        return np.arctan2(x - c.ARM_CENTER[0], y - c.ARM_CENTER[1])
    def why_not(self, x, y):
        bad = why_not(x, y)
        if bad: return bad
        if cv2.pointPolygonTest(self.hull, (x, y), True) < -1.5: return "outside taught area"
    def pose(self, kind, x, y):
        v = (self._terms([[x, y]]) @ self.fit[kind])[0]
        d2 = ((self.pts - [x, y]) ** 2).sum(1)
        if d2.min() < 1e-6: v = v + self.res[kind][d2.argmin()]           # exactly on a taught spot
        else:
            w = 1 / d2 ** 1.5; v = v + w @ self.res[kind] / w.sum()       # blend the corrections
        out = dict(zip(self.MOVE, v))
        if "rotate" in ARM:
            lo, hi = c.LIMITS["rotate"]
            order = np.argsort(np.abs(self._angle(*self.pts.T) - self._angle(x, y)))   # nearest spot first
            tries = [self.spots[i][kind]["rotate"] + self.k * (out["base"] - self.spots[i][kind]["base"]) for i in order]
            ok = [r for r in tries if lo <= r <= hi]       # skip a twist the servo cannot reach;
            out["rotate"] = ok[0] if ok else tries[0]      # another spot's (90 degree) twist works too
        return out
