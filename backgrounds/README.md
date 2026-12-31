# Backgrounds

Every `.py` file in this directory is one background animation. `luxeria_display.py` reads them at
start and shows them in the order of their file names, so the number in front sets the order
(`10_rainbow.py` before `20_aurora.py`). Files starting with `_` are left out, and so is a file that
fails to load (the log says why).

Those listed in `NOT_IN_ROTATION` in `config.py` don't get a turn, for example because they only belong to a sound.

To add one, put a file here that defines:

```python
def render(d, t, levels, into):
    return [[(r, g, b) for x in range(d.cols)] for y in range(d.rows)]
```

- `d`: the display. `d.rows`, `d.cols`, `d.ring` (True on the round display, where column
  `d.cols - 1` is next to column 0), and for Perlin noise `d.coords`, `d.row_z`, `d.hue_pos`.
  To move in step with the text: `d.fps`, `d.scroll_speed` and `d.text_scale`.
- `t`: seconds on the shared clock. Derive all movement from it, not from a counter of your own,
  so both displays and restarts stay in step.
- `levels`: brightness per column, 0.6 normally, down to 0.3 behind the white text and up to 0.9
  behind the black text. Use it so the text stays readable (`text_light` in `luxeria/gfx.py` helps).
- `into`: seconds since this background started, for animations that tell a story.

Return `d.rows` rows of `d.cols` pixels, each an `(r, g, b)` tuple of ints from 0 to 255.
Helpers such as `mix`, `scatter` and `PERLIN` are in `luxeria/gfx.py`.

To see it without a display, run `python emulator.py` in the main directory, and in a second terminal
`python luxeria_display.py --host 127.0.0.1 --background <name>`; it appears in the browser.
Or run `python preview.py <name>` (needs `pip install pillow`). It writes a GIF of both displays; `--sound <clip>` shows the animation for a clip.

Set `SHOW_TEXT = False` in the file to show the background without the scrolling text
(as `40_transalpin.py` does).

If a background depends on something that may be missing, define `ready()` as well (as `98_camera.py`
does). It is called from a few seconds before the background's turn; while it returns False the
background is skipped and the next one starts early. It must return at once.
