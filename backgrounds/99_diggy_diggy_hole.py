"""Diggy Diggy Hole, 0:54.417 to 1:24.417, with DIGGY on the ring."""
from luxeria.video import video_background

SHOW_TEXT = False

TITLE = [
    "####. ##### .###. .###. #...#",
    "#...# ..#.. #...# #...# #...#",
    "#...# ..#.. #.... #.... .#.#.",
    "#...# ..#.. #.### #.### ..#..",
    "#...# ..#.. #...# #...# ..#..",
    "#...# ..#.. #...# #...# ..#..",
    "####. ##### .###. .###. ..#..",
]

render = video_background(__file__, TITLE)
