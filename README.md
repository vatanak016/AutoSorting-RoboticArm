# Sorting arm: setup on the Pi
    sudo raspi-config        # Interface Options -> I2C -> enable, then reboot
    sudo apt install -y python3-picamera2 python3-opencv python3-gpiozero python3-lgpio python3-pil
    python3 -m venv --system-site-packages ~/armenv
    source ~/armenv/bin/activate
    pip install adafruit-blinka adafruit-circuitpython-pca9685
    i2cdetect -y 1           # should show 40 (servo board)

Then, inside this folder, run in order: 1_servo_test.py, 2_color_test.py, 3_teach.py, main.py
(for example `python3 1_servo_test.py`). Settings are in config.py.
The STOP button in code is not a safety cutoff. Also use a switch that cuts servo 5 V power.

Works on Raspberry Pi 5 (and 4) with Raspberry Pi OS Bookworm or newer. Do not use RPi.GPIO on a Pi 5.

## Wiring plan (BCM GPIO numbers)
| Part | Connect to |
|---|---|
| PCA9685 | SDA = GPIO 2, SCL = GPIO 3, VCC = 3.3 V, GND |
| Emergency button (signal) | GPIO 27 and GND |
| Start button (optional) | GPIO 17 and GND. You can press Enter instead |
| Red LED | GPIO 22 -> 330 ohm resistor -> LED -> GND |
| Distance sensor | TRIG 23, ECHO 24 through the 1k/2k divider, VCC 5 V, GND |

After wiring the distance sensor, set USE_ULTRASONIC = True in config.py.

## Teaching order (3_teach.py)
1. Save carry, bin_red, bin_green, bin_blue, open, closed.
2. Save view1. If it cannot see the whole board, also save view2 and view3.
3. At each view: `go view1`, then at least 5 `mark x y` commands with one cube, spread out.
4. Teach the 9 spots with `spot x y`, `above`, `grab`.
