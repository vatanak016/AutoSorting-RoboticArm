"""Checks the software without hardware:  python3 test_sim.py
Uses made-up arm lengths and a perfect fake camera, so it does NOT prove the real arm works."""
import os; os.environ["SIM"] = "1"
import builtins, math, runpy, tempfile, numpy as np, cv2
import config as c
c.LIMITS = {j: (500, 2500) for j in c.JOINTS}
import hardware, calibration as cal, main, vision
tmp = tempfile.mkdtemp()
hardware.LAST, cal.FILE = tmp + "/last.json", tmp + "/cal.json"
def pulses(x, y, z=6):                       # two 15 cm links, gripper straight down
    y -= c.ARM_CENTER[1]
    a, r = math.atan2(x, y), math.hypot(x, y); s = math.hypot(r, z)
    el = math.acos((s*s - 450) / 450); sh = math.atan2(z, r) + el/2
    us = 2000 / math.pi
    return dict(zip(cal.ARM, (1500+a*us, 1000+sh*us, 700+el*us, 1500+(sh-el)*us/2, 1500-a*us)))
P = lambda base, sh: dict(zip(cal.ARM, (base, sh, 1500, 1500, 1500)))
VIEWS = {"view1": P(1300, 1250), "view2": P(1700, 1250)}
POSES = dict(carry=P(1500,1500), bin_red=P(1200,1600), bin_green=P(1500,1600), bin_blue=P(1800,1600))
COL = {"red": (30,30,200), "green": (40,160,40), "blue": (190,80,20)}
world, the_arm = {}, [None]
def view_now():
    for n, p in VIEWS.items():
        if all(abs(the_arm[0].pos[j]-v) < .01 for j, v in p.items()): return n
def px(n, x, y):                             # each viewpoint sees half the board, tilted
    w = 1 + y * .006
    return 320 + (x + (7 if n == "view1" else -7)) * 21 / w, 460 - y * 17 / w
def photo():
    img = np.full((480,640,3), 225, np.uint8); n = view_now()
    assert n, "picture taken away from a viewpoint"
    for k, p in world.items():
        u, v = map(int, px(n, *p)); cv2.rectangle(img, (u-20,v-20), (u+20,v+20), COL[k], -1)
    return img
class Cam:
    def lock(self): assert view_now()
    def photo(self): return photo()
class FakeArm(hardware.Arm):
    held = None; grips = True; log = []
    def __init__(self, panel): super().__init__(panel); the_arm[0] = self
    def move(self, t):
        super().move(t)
        if t.get("gripper") == 1600 and self.grips:
            for k, p in list(world.items()):
                if all(abs(self.pos[j]-v) < 45 for j, v in pulses(*p).items()): self.held = k; world.pop(k)
        if t.get("gripper") == 1300 and self.held:
            b = [p for p in POSES if p != "carry" and abs(POSES[p]["base"]-self.pos["base"]) < 1][0]
            self.log.append((self.held, b)); self.held = None
# --- run the real teaching program with typed commands ---
def goto(p):
    for j, v in p.items():
        while abs(the_arm[0].pos[j]-v) > 1e-6:
            yield f"{j} {max(-100, min(100, v-the_arm[0].pos[j]))!r}"
def script():
    yield ""; yield "mark 0 12"                              # must be refused: not at a view
    for n, p in POSES.items(): yield from goto(p); yield "save " + n
    yield from goto({"gripper": 1600}); yield "save closed"
    yield from goto({"gripper": 1300}); yield "save open"
    for n, p in VIEWS.items():
        yield from goto(p); yield "save " + n; yield "go " + n
        s = -1 if n == "view1" else 1
        for m in [(0,9),(s*14,4),(0,22),(s*14,22),(s*7,14)]:
            world.clear(); world["green"] = m; yield f"mark {m[0]} {m[1]}"
        yield "look"
    yield "spot 0 6"                                         # must be refused: no-go circle
    for x, y in c.TEACH_SPOTS:
        yield f"spot {x} {y}"
        yield from goto(pulses(x, y, 11)); yield "above"
        yield from goto(pulses(x, y)); yield "grab"
    yield "show"; yield "q"
g = script(); real = builtins.input; said = []
builtins.input = lambda *a: next(g)
vision.Camera, hardware.Arm = Cam, FakeArm
rp = builtins.print; builtins.print = lambda *a, **k: said.append(" ".join(map(str, a)))
runpy.run_path("3_teach.py", run_name="__main__")
builtins.print, builtins.input = rp, real
assert "Type go view1 first" in said and "Not allowed: in no-go circle" in said
d = cal.load(); assert cal.missing(d) == [], cal.missing(d)
m = cal.Mapper(d["spots"])
worst = max(abs(m.pose("grab", x, y)[j] - v) for x in range(-12, 13, 2) for y in range(5, 24, 2)
            if m.why_not(x, y) is None for j, v in pulses(x, y).items())
print(f"Worst arm error between taught spots: {worst:.0f} us"); assert worst < 40
# --- run the real sorting loop ---
p = hardware.Panel(); a = FakeArm(p); a.start(); FakeArm.log.clear(); world.clear()
world.update(red=(-9, 12), green=(8, 18), blue=(9, 13))
assert main.run(a, p, d, m, photo, once=True) == {"red": 1, "green": 1, "blue": 1}
assert sorted(a.log) == [("blue","bin_blue"), ("green","bin_green"), ("red","bin_red")]
world["red"] = (0, 6)                        # in the no-go circle: leave it alone
assert main.run(a, p, d, m, photo, once=True) == {} and "red" in world
world["red"] = (-9, 12); a.grips = False
try: main.run(a, p, d, m, photo, once=True); raise SystemExit("should have faulted")
except RuntimeError: pass
p.stop_pressed = lambda: True
try: a.move({"base": 1900}); raise SystemExit("should have stopped")
except hardware.Stopped: assert not a.live
print("ALL TESTS PASSED")
