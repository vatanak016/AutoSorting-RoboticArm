"""All settings for the sorting arm. Change values here, not in the other files."""
# PCA9685 channel of each joint. CHECK with 1_servo_test.py.
JOINTS = {"base": 6, "shoulder": 5, "elbow": 4, "wrist": 3, "rotate": 2, "gripper": 1}   # PCA9685 channels, from 0_wiring_check.py
# Pulse limits in microseconds. Start narrow; widen a joint only after testing it.
LIMITS = {name: (1000, 2000) for name in JOINTS}
LIMITS["base"] = (500, 2500)           # set on the Pi. 1440 = forward, + turns left
LIMITS["shoulder"] = (500, 2500)       # set on the Pi. + goes up
LIMITS["elbow"] = (850, 2350)         # measured: 850 = folded in, 2350 = almost straight. + straightens
LIMITS["wrist"] = (1500, 2500)        # measured: 1500 = bent up, 2500 = bent down. + bends down
LIMITS["rotate"] = (500, 2500)        # widened on the Pi: views use 1380-2320. 2050 = fingers side to side
LIMITS["gripper"] = (1400, 1900)      # widened to find the widest open. Higher number = more closed
OFFSET = {"shoulder": 0}
BACKLASH = 30          # base always finishes a move turning right (-), so gear slack is the same every time
SPEED = 250            # fastest joint speed, microseconds of pulse per second
PCA_ADDRESS = 0x40

# GPIO (BCM numbers). Use None for a part that is not connected.
TRIG, ECHO = 23, 24    # ECHO needs the 1k/2k voltage divider from Lab 10
START_BUTTON = 17      # button to GND
STOP_BUTTON = 27       # button to GND
RED_LED = 22           # LED in series with a 330 ohm resistor to GND
USE_ULTRASONIC = False # set True after the sensor is wired and tested
TOO_CLOSE_CM = 10

# Camera and colors: copied from our working Cameradetect.py
IMAGE_SIZE = (640, 360)     # 16:9 = the camera's full width (4:3 cut off the sides)
CAMERA_UPSIDE_DOWN = True
MIN_AREA, MAX_AREA = 500, 60000    # cube size in pixels
EDGE_MAX_RATIO = 1.3   # cube touching the picture edge: keep it if its box is at most this long:wide
JOIN_GAP = 25                      # pieces closer than this many pixels count as one cube
# HSV ranges (low, high). Red wraps around, so it needs two.
COLORS = {
    "red":   [((0, 100, 80), (10, 255, 255)), ((170, 100, 80), (180, 255, 255))],
    "green": [((35, 70, 50), (85, 255, 255))],
    "blue":  [((90, 70, 50), (135, 255, 255))],
}

# Workspace in cm. (0, 0) is the middle of the arm-side (near) edge of the board.
# x = right, y = away from the arm (both as seen from behind the arm).
WORK_W, WORK_D = 35.5, 29.5
BUCKET_W, BUCKET_D = WORK_W / 3, 6.0     # three buckets just past the far edge
CUBE = 4.0
NO_GO_RADIUS = 5.0                       # circle of 10 cm diameter
BASE_SQUARE = 8.8                        # arm base is 8.8 x 8.8 cm, fully on the board, touching the near edge
ARM_CENTER = (0.0, BASE_SQUARE / 2)      # so the arm's turning center is at (0, 4.4)
# Pi and electronics: right of the arm base to the right edge, as deep as the base (no cubes)
ELECTRONICS = (BASE_SQUARE / 2, BASE_SQUARE)       # (starts at x, depth) in cm: 8.8 deep, same as the base
ELECTRONICS_GAP = 1.0                    # keep cubes at least this far from it
CLEARANCE = 1.0                          # extra gap outside the 10 cm circle (1 cm so boxes c5 r4 and c6 r4 can be used)
# Grid boxes crossed out on the board: no cubes there (columns c1-c10 left to right, rows r1-r8 from the arm)
GRID_COLS, GRID_ROWS = 10, 8
NO_CUBE_BOXES = [(1, 1), (2, 1), (3, 1), (4, 1), (3, 2), (4, 2), (3, 3), (4, 3),
                 (5, 3), (6, 3), (7, 3), (8, 3), (9, 3), (10, 3)]
# Suggested places to teach (x, y); choose others if the arm cannot reach one
TEACH_SPOTS = [(-15.97, 5.53), (-12.43, 5.53), (-5.33, 12.91), (5.33, 12.91), (15.97, 12.91),
               (-15.97, 27.66), (15.97, 27.66), (-8.88, 20.28), (-1.78, 20.28), (8.88, 20.28),
               # extra spots for the far half of the board, where the arm stretches out
               (-8.88, 27.66), (1.78, 27.66), (8.88, 27.66),
               (-5.33, 23.97), (5.33, 23.97), (12.43, 23.97),
               (15.97, 20.28), (-5.33, 16.59), (1.78, 16.59)]   # box centers

# Measured arm sizes in cm (for the report; the code learns positions by teaching)
ARM_CM = {"base_plate": 2.7, "shoulder_height_above_plate": 10.6, "shoulder_to_elbow": 10.5,
          "elbow_to_wrist": 12.0, "wrist_to_gripper": 7.0, "gripper_fingers": 11.0}
