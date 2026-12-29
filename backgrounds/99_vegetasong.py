"""Last 30 seconds of the Vegeta intro, with a scrolling title on the ring."""
from luxeria.video import video_background

SHOW_TEXT = False

TITLE = [
    "#...# ##### .###. ##### ##### .###.",
    "#...# #.... #...# #.... ..#.. #...#",
    "#...# #.... #.... #.... ..#.. #...#",
    "#...# ####. #.### ####. ..#.. #####",
    "#...# #.... #...# #.... ..#.. #...#",
    ".#.#. #.... #...# #.... ..#.. #...#",
    "..#.. ##### .###. ##### ..#.. #...#",
]

render = video_background(__file__, TITLE)
