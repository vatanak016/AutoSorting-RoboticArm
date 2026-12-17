"""Wiring check, no other files needed:  python3 0_wiring_check.py
Wiggles channels 0-15 one at a time so you can see which servo is on which channel."""
import time, board
from adafruit_pca9685 import PCA9685

pca = PCA9685(board.I2C(), address=0x40)
pca.frequency = 50
def us(ch, pulse): pca.channels[ch].duty_cycle = int(pulse / 20000 * 65535)

print("Servo board found. Hold the arm. Each channel goes 1400 -> 1600 -> 1500, then turns off.")
try:
    for ch in range(16):
        input(f"Press Enter to wiggle channel {ch}... ")
        for p in (1500, 1400, 1600, 1500):
            us(ch, p); time.sleep(0.6)
        pca.channels[ch].duty_cycle = 0
        print(f"  channel {ch} done. Which joint moved? (write it down)")
finally:
    for ch in range(16): pca.channels[ch].duty_cycle = 0
    print("All servo signals off.")
