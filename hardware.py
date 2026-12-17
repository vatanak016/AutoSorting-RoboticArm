"""Servos, buttons, distance sensor and LED. Status messages print in the terminal."""
import json, os, time
import config as c

SIM = os.environ.get("SIM") == "1"      # SIM=1 runs without any hardware
HERE = os.path.dirname(os.path.abspath(__file__))
LAST = os.path.join(HERE, "last_pose.json")

class Stopped(Exception):
    """The stop button was pressed."""

class Panel:
    def __init__(self):
        self.led = self.start = self.stop = self.sonar = None
        self.last = None
        if SIM: return
        from gpiozero import Button, LED, DistanceSensor
        if c.RED_LED is not None: self.led = LED(c.RED_LED)
        if c.START_BUTTON is not None: self.start = Button(c.START_BUTTON)
        if c.STOP_BUTTON is not None: self.stop = Button(c.STOP_BUTTON)
        if c.USE_ULTRASONIC and c.TRIG is not None:
            self.sonar = DistanceSensor(echo=c.ECHO, trigger=c.TRIG, max_distance=2)

    def show(self, *lines):
        if lines == self.last: return
        self.last = lines
        print(" | ".join(lines))

    def alarm(self, on):
        if self.led: self.led.on() if on else self.led.off()

    def stop_pressed(self):
        return bool(self.stop and self.stop.is_pressed)

    def too_close(self):
        return bool(self.sonar and self.sonar.distance * 100 < c.TOO_CLOSE_CM)

class Arm:
    def __init__(self, panel):
        self.panel, self.live, self.pca = panel, False, None
        self.pos = {j: 1500 for j in c.JOINTS}
        if os.path.exists(LAST):
            with open(LAST) as f: self.pos.update(json.load(f))
        self.pos = {j: self.clip(j, v) for j, v in self.pos.items()}
        if not SIM:
            import board
            from adafruit_pca9685 import PCA9685
            self.pca = PCA9685(board.I2C(), address=c.PCA_ADDRESS)
            self.pca.frequency = 50
        self.release()

    @staticmethod
    def clip(joint, us):
        lo, hi = c.LIMITS[joint]
        return max(lo, min(hi, float(us)))

    def _write(self, joint, us):
        us = max(500, min(2500, us + getattr(c, "OFFSET", {}).get(joint, 0)))   # replaced-servo correction
        if self.pca:
            self.pca.channels[c.JOINTS[joint]].duty_cycle = int(us / 20000 * 65535)

    def start(self, joints=None):
        """Turn servos on one at a time. They JUMP to the last saved position."""
        for j in joints or c.JOINTS:
            self.check()
            self._write(j, self.pos[j])
            if not SIM: time.sleep(0.5)
        self.live = True

    def release(self):
        """Stop all servo signals. The arm can drop!"""
        self.live = False
        if self.pca:
            for ch in c.JOINTS.values(): self.pca.channels[ch].duty_cycle = 0

    def check(self):
        if self.panel.stop_pressed():
            self.release()
            raise Stopped()

    def move(self, target):
        """Move smoothly. The base always ends its move turning right (-), to take up gear slack."""
        b = target.get("base")
        if b is not None and c.BACKLASH and b > self.pos["base"] + 1:
            self._glide({**target, "base": b + c.BACKLASH})
        self._glide(target)

    def _glide(self, target):
        """Move smoothly, with every joint finishing together."""
        target = {j: self.clip(j, v) for j, v in target.items()}
        begin = {j: self.pos[j] for j in target}
        far = max((abs(target[j] - begin[j]) for j in target), default=0)
        steps = max(1, int(far / c.SPEED * 50))
        i, waiting = 0, False
        while i < steps:
            self.check()
            if self.panel.too_close():              # hold still until the path is clear
                self.panel.alarm(True)
                if not waiting: self.panel.show("PAUSED", "Object too close")
                waiting = True
                time.sleep(0.05)
                continue
            if waiting:
                waiting = False
                self.panel.alarm(False); self.panel.show("Moving again")
            i += 1
            t = i / steps
            t = t * t * (3 - 2 * t)                 # gentle start and stop
            for j in target:
                self.pos[j] = begin[j] + (target[j] - begin[j]) * t
                self._write(j, self.pos[j])
            if not SIM: time.sleep(0.02)
        with open(LAST, "w") as f: json.dump(self.pos, f)

    def wait(self, seconds):
        end = time.monotonic() + (0 if SIM else seconds)
        while time.monotonic() < end:
            self.check(); time.sleep(0.02)
