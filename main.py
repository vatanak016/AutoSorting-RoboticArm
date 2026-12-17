"""Autonomous color sorting. Run:  python3 main.py"""
import math, select, sys, time
import calibration as cal
from hardware import Arm, Panel, Stopped
from vision import find_cubes
from workspace import Workspace
import config as c
W, H = c.IMAGE_SIZE

def sort_one(arm, panel, d, mapper, cube):
    color, x, y = cube
    P, G = d["poses"], d["gripper"]
    above, grab = mapper.pose("above", x, y), mapper.pose("grab", x, y)
    panel.show("Picking up", color)
    arm.move({"gripper": G["open"]})
    arm.move(P["carry"])
    arm.move(above); arm.wait(0.5)          # let the arm stop swinging before going down
    arm.move(grab)
    arm.move({"gripper": G["closed"]}); arm.wait(0.4)
    arm.move(above); arm.move(P["carry"])
    panel.show("Placing", color)
    arm.move(P["bin_" + color])
    arm.move({"gripper": G["open"]}); arm.wait(0.4)
    arm.move(P["carry"])

def look(arm, d, mappers, photo, name, panel, quiet=False, direct=False):
    """Go to one viewpoint and list cubes as (color, x cm, y cm).
    direct=True: sweep straight from the previous viewpoint instead of going by way of carry."""
    if not direct: arm.move(d["poses"]["carry"])
    arm.move(d["views"][name]["pose"]); arm.wait(1.0)
    ws, out = d_ws(d, name), []
    for color, u, v, _ in find_cubes(photo()):
        x, y = ws.cm(u, v)
        bad = mappers.why_not(x, y) if ws.covers(x, y) else "outside workspace"
        if bad is None and better_view(d, name, u, v, x, y): continue   # picked up from the other view
        if bad is None: out.append((color, x, y))
        elif bad != "outside workspace" and not quiet: panel.show("Skipping " + color, bad)
    return out

def d_ws(d, name): return Workspace(d["views"][name]["marks"])

def margin(u, v): return min(u, W - u, v, H - v)          # pixels to the nearest picture edge

def better_view(d, name, u, v, x, y):
    """A cube at the edge of the picture can be cut off, which shifts its center.
    If another view has the same spot nearer the middle of its picture, leave the cube for that view."""
    here = margin(u, v)
    if here > 90: return None
    for other in d["views"]:
        if other != name and d_ws(d, other).covers(x, y) and margin(*d_ws(d, other).pixel(x, y)) > here + 40:
            return other

def box(x, y):
    return "c%d r%d" % (int((x + c.WORK_W / 2) // (c.WORK_W / c.GRID_COLS)) + 1, int(y // (c.WORK_D / c.GRID_ROWS)) + 1)

def run(arm, panel, d, mapper, photo, once=False):
    counts, fails = {}, 0
    while True:
        seen = False
        # sweep the board left to right: view1 (far left, base high) first, then view2, view3...
        for i, view in enumerate(d["views"]):
            panel.show("Searching", view)
            cubes = look(arm, d, mapper, photo, view, panel, direct=i > 0)
            if not cubes: continue
            seen, cube = True, cubes[0]
            print("  %s cube seen at x=%.1f y=%.1f cm (%s) from %s" % (cube[0], cube[1], cube[2], box(*cube[1:]), view))
            sort_one(arm, panel, d, mapper, cube)
            # Same color still in the same place means the pickup missed
            left = look(arm, d, mapper, photo, view, panel, quiet=True)
            if any(f[0] == cube[0] and math.dist(f[1:], cube[1:]) < 2.5 for f in left):
                fails += 1; panel.alarm(True); panel.show("Missed cube", "Try %d of 3" % fails)
                if fails == 3: raise RuntimeError("Missed 3 times")
            else:
                fails = 0; panel.alarm(False)
                counts[cube[0]] = counts.get(cube[0], 0) + 1
                panel.show("Sorted " + cube[0], str(counts))
            break                                   # search again from the start
        if not seen:
            panel.show("No cubes found", "Sorted: %d" % sum(counts.values()))
            if once: return counts
            arm.wait(2)

def main():
    d, panel = cal.load(), Panel()
    if cal.missing(d): raise SystemExit("Run 3_teach.py first. Missing: %s" % cal.missing(d))
    mapper = cal.Mapper(d["spots"])
    from vision import Camera
    cam, arm = Camera(), Arm(panel)
    panel.show("Ready", "Press START")
    print("Arm will jump to its last position. Support it and keep hands clear.")
    print("Press START, or Enter on the keyboard.")
    while not (panel.start and panel.start.is_pressed):
        if select.select([sys.stdin], [], [], 0.05)[0]: sys.stdin.readline(); break
    try:
        arm.start()
        arm.move(d["poses"]["carry"]); arm.move(next(iter(d["views"].values()))["pose"]); cam.lock()
        run(arm, panel, d, mapper, cam.photo)
    except Stopped:
        panel.alarm(True); panel.show("STOPPED", "Restart program"); time.sleep(3)
    except KeyboardInterrupt:
        arm.release(); panel.show("STOPPED by keyboard")
    except Exception as e:
        panel.alarm(True); panel.show("FAULT", str(e)[:20])
        print("Servos are still holding. Support the arm, then press Enter to turn them off.")
        try:
            while not panel.stop_pressed():
                if select.select([sys.stdin], [], [], 0.1)[0]: break
        finally: arm.release()
        raise
if __name__ == "__main__": main()
