"""Settings to go through before an event. How the animations look is set in their own files.

Not in here, because the repository is public: the loudspeaker (speaker_secrets.py) and the camera
(camera_secrets.py). The push button has its settings at the top of button/pushbutton.py.
"""
# ring=True: the pixels wrap around (round display), so noise and text wrap seamlessly.
# text_scale: each font pixel becomes text_scale x text_scale display pixels.
# black_widen: pixels added to the right of every black stroke. While the text scrolls, the eye blends
# successive frames, which makes light strokes wider and dark ones narrower by the pixels moved per frame.
DISPLAYS = [
    dict(name="round", host="151.218.14.87", port=54321, rows=9, cols=110, ring=True, text_scale=1),
    dict(name="square", host="151.218.14.75", port=54321, rows=24, cols=48, ring=False, text_scale=2, black_widen=1),
]

TEXT = "Luxeria"            # scrolls over the backgrounds; new letters have to be added to luxeria/font.py

BACKGROUND_INTERVAL = 30.0  # seconds each background is shown before switching to the next
# Files in backgrounds/ (without number and .py) that don't get a turn. They still show up with their
# sound, if they have one, and with --background.
NOT_IN_ROTATION = [
    "pikachu_on_acid",      # only while its clip plays
    "40c3_transalpin",      # made for the 40C3
    "transalpin_red",       # made for the 40C3
]
