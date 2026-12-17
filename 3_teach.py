"""Teach the arm its positions. Type help for commands."""
import math
import calibration as cal, config as c
from hardware import Arm, Panel, Stopped
import cv2, os, subprocess
from vision import Camera, find_cubes, draw
from workspace import Workspace, why_not
HELP = """MOVE      base 20 / elbow -10     one joint (max 100 per step)
          go carry / go view1     move to a saved pose
SAVE      save carry              high, safe pose (then bin_red, bin_green, bin_blue)
          save open / save closed gripper (closed = just firm, not buzzing)
          save view1              viewpoint for the camera (view2, view3 if needed)
CAMERA    mark -10 15             ONE cube centered at x=-10, y=15 cm; use 4+ per view,
                                  spread out. Must be at that view ("go view1")
          look                    list the cubes seen from this view
          pic                     show what the camera sees now (also saved as view.jpg)
ARM       spot -12 5              cube centered at x=-12, y=5 cm. Then move the arm:
          above, then grab        save the arm over the cube, then around it
          spots                   suggested spots
OTHER     show / undo (last spot) / unmark (last mark here) / help / q"""

def main():
    d, panel = cal.load(), Panel()
    arm, cam, spot, view = Arm(panel), Camera(), None, None
    input("Servos will jump to their last position. Put the arm near it, support it, press Enter.")
    try:
        arm.start(); print(HELP)
        while True:
            w = input("> ").split()
            if not w: continue
            try:
                if w[0] == "q": break
                elif w[0] == "help": print(HELP)
                elif w[0] in c.JOINTS:
                    if w[0] != "gripper": view = None       # no longer exactly at a viewpoint
                    arm.move({w[0]: arm.pos[w[0]] + max(-100, min(100, float(w[1])))})
                    print(f"{w[0]} = {arm.pos[w[0]]:.0f}, limits {c.LIMITS[w[0]]}")
                elif w[0] == "show":
                    print({j: round(v) for j, v in arm.pos.items()}); print("Missing:", cal.missing(d) or "nothing")
                elif w[0] == "save" and w[1] in ("open", "closed"):
                    d["gripper"][w[1]] = arm.pos["gripper"]; cal.save(d); print("Saved")
                elif w[0] == "save" and w[1] in cal.NEEDED:
                    d["poses"][w[1]] = {j: arm.pos[j] for j in cal.ARM}; cal.save(d); print("Saved")
                elif w[0] == "save" and w[1].startswith("view"):
                    d["views"][w[1]] = {"pose": {j: arm.pos[j] for j in cal.ARM}, "marks": []}
                    cal.save(d); print(f"Saved with no marks. Type: go {w[1]}")
                elif w[0] == "go":
                    target = d["views"][w[1]]["pose"] if w[1] in d["views"] else d["poses"][w[1]]
                    if w[1] not in d["poses"]: arm.move(d["poses"]["carry"])   # same approach every time
                    view = None; arm.move(target)
                    if w[1] in d["views"]: view = w[1]; arm.wait(1.0); cam.lock()
                elif w[0] in ("mark", "look"):
                    if not view: print("Type go view1 first"); continue
                    f = find_cubes(cam.photo())
                    if w[0] == "look":
                        for k in f: print(k[0], "pixel", (round(k[1]), round(k[2])), "area", round(k[3]))
                        if len(d["views"][view]["marks"]) >= 4:
                            ws = Workspace(d["views"][view]["marks"])
                            for k in f: print(k[0], "cm (%.1f, %.1f)" % ws.cm(k[1], k[2]))
                        continue
                    x, y = float(w[1]), float(w[2])
                    if len(f) != 1: print(f"Need exactly 1 cube, but I see {len(f)}:", f); continue
                    if why_not(x, y) == "outside workspace": print("Outside workspace"); continue
                    marks = d["views"][view]["marks"]
                    marks.append([f[0][1], f[0][2], x, y]); cal.save(d); print(f"Mark {len(marks)} saved")
                    if len(marks) > 4: print("Largest camera error: %.1f cm (over 0.7 = check marks)" % Workspace(marks).error)
                elif w[0] == "unmark" and view and d["views"][view]["marks"]:
                    d["views"][view]["marks"].pop(); cal.save(d); print("Deleted")
                elif w[0] == "pic":
                    img = cam.photo(); f = find_cubes(img); draw(img, f)
                    path = os.path.abspath("view.jpg"); cv2.imwrite(path, img)
                    print(f"{len(f)} cube(s) seen. Picture saved: {path} (opening it, close it when done)")
                    try: subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except OSError: print("Could not open it: open view.jpg in the file manager")
                elif w[0] == "spots": print(c.TEACH_SPOTS)
                elif w[0] == "spot":
                    x, y = float(w[1]), float(w[2]); bad = why_not(x, y)
                    spot = None if bad else {"cm": [x, y]}
                    print("Not allowed: " + bad if bad else "Move over it, type above")
                elif w[0] in ("above", "grab"):
                    if not spot: print("Type spot first"); continue
                    if w[0] == "grab" and "above" not in spot: print("Save above first"); continue
                    spot[w[0]] = {j: arm.pos[j] for j in cal.ARM}; print("Saved")
                    if w[0] == "grab":
                        d["spots"] = [s for s in d["spots"] if math.dist(s["cm"], spot["cm"]) > 0.5] + [spot]
                        cal.save(d); spot = None
                        print(f"{len(d['spots'])} spots. Lift away before turning.")
                elif w[0] == "undo" and d["spots"]: d["spots"].pop(); cal.save(d); print("Deleted")
                else: print("Type help")
            except (IndexError, KeyError, ValueError) as e: print("Could not do that:", e)
        if len(d["spots"]) >= 9:
            try: print(f"Largest arm error: {cal.Mapper(d['spots']).error:.0f} us (over 25 = redo a bad spot)")
            except ValueError as e: print(e)
    except (Stopped, KeyboardInterrupt): print("\nSTOPPED")
    finally: arm.release()
if __name__ == "__main__": main()
