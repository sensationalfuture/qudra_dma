import time

import board
import digitalio
import neopixel

import pwmio
from adafruit_motor import servo


NUM_PIXELS = 46
RING_BRIGHTNESS = 0.1
BRIGHTNESS = 0.1
STEP_DELAY = 0.08
SINGLE_NEO_TIME = 0.5

YELLOW = (255, 255, 0)
OFF = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
PURPLE = (128, 0, 255)
AQUA = (0, 255, 255)

external_power = digitalio.DigitalInOut(board.EXTERNAL_POWER)
external_power.direction = digitalio.Direction.OUTPUT
external_power.value = True

sensor = digitalio.DigitalInOut(board.EXTERNAL_BUTTON)
sensor.direction = digitalio.Direction.INPUT
sensor.pull = digitalio.Pull.UP

flower_colors = (PURPLE, YELLOW, AQUA)
flower_servos = []
flower_rings = []
flower_angles = [0, 0, 0]

for servo_pin, ring_pin in (
    (board.D10, board.D5),
    (board.D11, board.D6),
    (board.D12, board.D9),
):
    pwm = pwmio.PWMOut(servo_pin, duty_cycle=2 ** 15, frequency=50)
    flower_servo = servo.Servo(pwm)
    flower_servo.angle = 0
    flower_servos.append(flower_servo)

    flower_ring = neopixel.NeoPixel(ring_pin, 12, brightness=RING_BRIGHTNESS, auto_write=False)
    flower_ring.fill(OFF)
    flower_ring.show()
    flower_rings.append(flower_ring)


def open_flower(index):
    for angle in range(0, 181, 5):
        if sensor.value:
            return False
        brightness = angle / 180
        flower_rings[index].fill(
            tuple(int(channel * brightness) for channel in flower_colors[index])
        )
        flower_rings[index].show()
        flower_servos[index].angle = angle
        flower_angles[index] = angle
        time.sleep(0.05)
    return not sensor.value


def close_flower(index):
    start_angle = flower_angles[index]
    for angle in range(start_angle, -1, -5):
        flower_servos[index].angle = angle
        flower_angles[index] = angle
        brightness = angle / 180
        flower_rings[index].fill(
            tuple(int(channel * brightness) for channel in flower_colors[index])
        )
        flower_rings[index].show()
        time.sleep(0.05)

single_neo = neopixel.NeoPixel(board.D13, 1, brightness=0.3)
single_neo[0] = OFF

pixels = neopixel.NeoPixel(
    board.EXTERNAL_NEOPIXELS,
    NUM_PIXELS,
    brightness=BRIGHTNESS,
    auto_write=False,
)

pixels.fill(OFF)
pixels.show()

print("ready, squeeze the sensor")

lit = 0
flowers_open = 0
presses = 0
was_pressed = False
pressed_at = 0.0
last_step = time.monotonic()
last_beat = time.monotonic()
last_single_neo_toggle = time.monotonic()
single_neo_on = False

while True:
    now = time.monotonic()
    pressed = not sensor.value

    if pressed:
        single_neo_on = False
        single_neo[0] = OFF
        last_single_neo_toggle = now
    elif now - last_single_neo_toggle >= SINGLE_NEO_TIME:
        last_single_neo_toggle = now
        single_neo_on = not single_neo_on
        single_neo[0] = RED if single_neo_on else OFF

    if pressed and not was_pressed:
        presses += 1
        pressed_at = now
        print("PRESSED   count:", presses)
    elif was_pressed and not pressed:
        print("released  held: {:.2f}s".format(now - pressed_at))

    was_pressed = pressed

    if now - last_step >= STEP_DELAY:
        last_step = now

        if pressed:
            if lit < NUM_PIXELS:
                pixels[NUM_PIXELS - 1 - lit] = YELLOW
                lit += 1
                pixels.show()
            elif flowers_open < len(flower_servos):
                if open_flower(flowers_open):
                    flowers_open += 1
                else:
                    close_flower(flowers_open)
        elif flowers_open > 0:
            flowers_open -= 1
            close_flower(flowers_open)
        elif lit > 0:
            lit -= 1
            pixels[NUM_PIXELS - 1 - lit] = OFF
            pixels.show()

    if now - last_beat >= 3.0:
        last_beat = now
        print("lit:", lit, "state:", "pressed" if pressed else "open")

    time.sleep(0.02)
    
    