"""Test ONE servo at a time, to learn which channel moves which joint."""
from hardware import Arm, Panel, Stopped
import config as c
arm = Arm(Panel())
name = input(f"Joint to test {list(c.JOINTS)}: ").strip()
if name not in c.JOINTS: raise SystemExit("Not a joint name")
input(f"Channel {c.JOINTS[name]} will jump to {arm.pos[name]:.0f}. Support the arm, clear the area, press Enter.")
try:
    arm.start([name])
    while True:
        t = input(f"{name} = {arm.pos[name]:.0f}. Type a change (like 20 or -20), or q: ").strip()
        if t == "q": break
        try: arm.move({name: arm.pos[name] + max(-100, min(100, float(t)))})
        except ValueError: print("Type a number")
except (Stopped, KeyboardInterrupt): print("\nSTOPPED")
finally: arm.release()
