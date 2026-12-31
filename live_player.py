#!/usr/bin/env python3
"""Zero-dependency interactive live player for all LuXeria 40C3 Python animations.

Start with:
    python3 live_player.py

Opens a pixel-sharp live viewer in your web browser (no pip packages, no pillow,
no ffmpeg, no tkinter needed). Lets you click through every LED background,
every loudspeaker clip animation, and the Raspberry Pi 400x1280 HDMI phone display
at native pixel resolution with zero motion blur or compression ghosting.
"""
import argparse
import base64
import http.server
import importlib.util
import json
import os
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "hdmi-display"))

# Prevent background network polling to the 40C3 venue speaker when running offline at home
from luxeria import speaker
speaker.SPEAKER_ENABLED = False

import luxeria_display as show

# Load Pi HDMI display renderer if present
hdmi_mod = None
hdmi_path = HERE / "hdmi-display" / "40c3_display.py"
if hdmi_path.is_file():
    spec = importlib.util.spec_from_file_location("hdmi_40c3_display", hdmi_path)
    hdmi_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hdmi_mod)

CLIP_TRIGGERS = [
    ("rickroll", "Rickroll (Musikvideo)"),
    ("pipi-langstrumpf", "Pippi Langstrumpf"),
    ("Explosion", "Explosion (Feuerball)"),
    ("pink-fluffy-unicorns", "Pink Fluffy Unicorns"),
    ("Doener_mit_allem", "Döner mit allem"),
    ("Umparken", "Schieben != Umparken"),
    ("windows-xp-error-song", "Windows XP Error Video"),
    ("Windows_BSOD", "Windows XP BSOD"),
    ("Wlan_Kabel", "WLAN-Kabel"),
    ("lassen_sie_ihr_gepaeck_nicht_unbeaufsich", "Unbeaufsichtigtes Gepäck"),
    ("grund_dafuer_ist_fehlendes_fahrpersonal", "Fehlendes Fahrpersonal"),
    ("@fahrplan", "40C3 Fahrplan"),
    ("simpsons", "The Simpsons"),
    ("tetris", "Tetris"),
    ("fahrstuhl-absturz", "Fahrstuhl"),
    ("i-dream-of-jeannie", "I Dream of Jeannie"),
    ("oiia", "OIIA Spinning Cat"),
    ("we-are-number-one", "We Are Number One"),
    ("free-mp3", "Free.mp3"),
    ("meow", "Happy Winkekatze"),
    ("live", "Live-Durchsage (On Air)"),
]

PHONE_KEYS_DEMO = {
    "0": "pipi-langstrumpf",
    "1": "rickroll",
    "2": "Doener_mit_allem",
    "3": "Explosion",
    "4": "pink-fluffy-unicorns",
    "5": "lassen_sie_ihr_gepaeck_nicht_unbeaufsich",
    "6": "Wlan_Kabel",
    "7": "tetris",
    "8": "simpsons",
    "9": "Umparken",
}


class Simulator:
    def __init__(self):
        self.lock = threading.Lock()
        self.square = show.Display(**next(c for c in show.DISPLAYS if not c["ring"]))
        self.ring = show.Display(**next(c for c in show.DISPLAYS if c["ring"]))
        self.hdmi = (
            hdmi_mod.Congress40C3Renderer(400, 1280, bpp=32, r_off=16, g_off=8, b_off=0)
            if hdmi_mod
            else None
        )
        self.bgs = {b.background_name: b for b in show.BACKGROUNDS}
        self.bg_names = [b.background_name for b in show.BACKGROUNDS]

        self.mode = "background"  # "auto" | "background" | "clip"
        self.selected_bg = "rickroll" if "rickroll" in self.bgs else self.bg_names[0]
        self.selected_clip = ""
        self.show_text_override = True
        self.no_motion_blur = True
        self.offhook = False
        self.dialed_digit = ""
        self.started_at = time.monotonic()

    def set_state(self, params):
        with self.lock:
            if "mode" in params:
                self.mode = params["mode"]
                self.started_at = time.monotonic()
            if "bg" in params and params["bg"] in self.bgs:
                self.selected_bg = params["bg"]
                self.mode = "background"
                self.dialed_digit = ""
                self.started_at = time.monotonic()
            if "clip" in params:
                self.selected_clip = params["clip"]
                self.mode = "clip"
                self.started_at = time.monotonic()
            if "offhook" in params:
                self.offhook = params["offhook"] == "1"
                if not self.offhook:
                    self.dialed_digit = ""
            if "dial" in params:
                d = params["dial"]
                if d in PHONE_KEYS_DEMO:
                    self.offhook = True
                    self.dialed_digit = d
                    self.selected_clip = PHONE_KEYS_DEMO[d]
                    self.mode = "clip"
                    self.started_at = time.monotonic()
            if "noblur" in params:
                self.no_motion_blur = params["noblur"] == "1"
            if "text" in params:
                self.show_text_override = params["text"] == "1"

    def _render_led_pair(self, into):
        t = 10000.0 + into
        # Toggle artificial motion blur trail cleanly
        orig_blur_sq, orig_blur_rg = self.square.blur_length, self.ring.blur_length
        if self.no_motion_blur:
            self.square.blur_length = 0
            self.ring.blur_length = 0
        try:
            out = {}
            for disp in (self.square, self.ring):
                if self.mode == "auto":
                    frame = show.scene(disp, t)
                elif self.mode == "clip" and self.selected_clip:
                    snd = self.selected_clip
                    if snd not in speaker.VOICES and not snd.startswith(("@", "clip:")):
                        snd = "clip:" + snd
                    bg_name = speaker.background_for(snd)
                    if bg_name and bg_name in self.bgs:
                        frame = self.bgs[bg_name](disp, t, disp.column_levels(t), into)
                    else:
                        frame = disp.speaker_screen.render(t, snd, 10000.0)
                else:
                    bg = self.bgs.get(self.selected_bg, show.BACKGROUNDS[0])
                    frame = bg(disp, t, disp.column_levels(t), into)
                    if bg.show_text and self.show_text_override:
                        disp.draw_text(frame, t)

                raw = bytearray(disp.rows * disp.cols * 3)
                idx = 0
                for row in frame:
                    for r, g, b in row:
                        raw[idx] = max(0, min(255, int(r)))
                        raw[idx + 1] = max(0, min(255, int(g)))
                        raw[idx + 2] = max(0, min(255, int(b)))
                        idx += 3
                out[disp.name] = bytes(raw)
            return out
        finally:
            self.square.blur_length = orig_blur_sq
            self.ring.blur_length = orig_blur_rg

    def render_packet(self, want_hdmi=True):
        with self.lock:
            into = time.monotonic() - self.started_at
            leds = self._render_led_pair(into)
            hdmi_rgb = b""
            if want_hdmi and self.hdmi and hdmi_mod:
                if self.mode == "clip" and self.selected_clip:
                    st = hdmi_mod.DisplayState(
                        mode="active",
                        sound=self.selected_clip,
                        theme=hdmi_mod.classify_sound(self.selected_clip),
                        dialed_digit=self.dialed_digit,
                        keys=PHONE_KEYS_DEMO,
                    )
                elif self.offhook:
                    st = hdmi_mod.DisplayState(mode="offhook", keys=PHONE_KEYS_DEMO)
                else:
                    st = hdmi_mod.DisplayState(mode="idle", keys=PHONE_KEYS_DEMO)
                bgrx = self.hdmi.render(into, state=st)
                # Downsample 400x1280 by 2x (200x640) exact pixel center for fast 24fps localhost transfer
                w_out, h_out = 200, 640
                buf = bytearray(w_out * h_out * 3)
                j = 0
                for y in range(0, 1280, 2):
                    row_off = y * 400 * 4
                    for x in range(0, 400, 2):
                        i = row_off + x * 4
                        buf[j] = bgrx[i + 2]
                        buf[j + 1] = bgrx[i + 1]
                        buf[j + 2] = bgrx[i]
                        j += 3
                hdmi_rgb = bytes(buf)

            meta = {
                "mode": self.mode,
                "bg": self.selected_bg,
                "clip": self.selected_clip,
                "offhook": self.offhook,
                "dialed": self.dialed_digit,
                "noblur": self.no_motion_blur,
                "text": self.show_text_override,
                "into": round(into, 2),
            }
        # Binary packet: [4-byte meta len][meta JSON][3456B square][2970B ring][optional 384000B hdmi]
        meta_bytes = json.dumps(meta).encode("utf-8")
        return (
            len(meta_bytes).to_bytes(4, "little")
            + meta_bytes
            + leds["square"]
            + leds["round"]
            + hdmi_rgb
        )


HTML_PAGE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>LuXeria 40C3 – Live Python Animation Player</title>
<style>
  :root { --bg: #0b0e13; --panel: #151a23; --line: #283040; --txt: #e7ecf3; --muted: #8d99ae; --acc: #13d2c3; --pink: #f5559e; --amb: #ffbe37; --grn: #75d74b; }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--txt); font: 14px/1.45 system-ui, -apple-system, sans-serif; }
  header { padding: 14px 22px; border-bottom: 1px solid var(--line); display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
  header h1 { margin: 0; font-size: 18px; color: var(--acc); }
  .badge { padding: 3px 9px; border-radius: 99px; background: #1e2736; color: var(--amb); font-size: 12px; font-weight: 600; }
  main { display: grid; grid-template-columns: 1fr 310px; gap: 18px; padding: 18px 22px; align-items: start; }
  @media (max-width: 1020px) { main { grid-template-columns: 1fr; } }
  .panel { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 16px; }
  h2 { margin: 0 0 10px; font-size: 12px; text-transform: uppercase; letter-spacing: .07em; color: var(--muted); }
  .screens { display: flex; flex-direction: column; gap: 16px; align-items: center; }
  canvas { background: #000; border: 2px solid #2b3445; border-radius: 6px; image-rendering: pixelated; image-rendering: crisp-edges; max-width: 100%; }
  .btns { display: flex; flex-wrap: wrap; gap: 6px; }
  button { font: inherit; font-size: 13px; color: var(--txt); background: #1f2633; border: 1px solid var(--line); border-radius: 7px; padding: 6px 11px; cursor: pointer; }
  button:hover { background: #2a3344; border-color: var(--acc); }
  button.active { background: #133b3a; border-color: var(--acc); color: #fff; font-weight: 600; }
  button.clip.active { background: #3c1630; border-color: var(--pink); }
  .keypad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; max-width: 190px; margin-top: 8px; }
  .keypad button { font-weight: 700; font-size: 15px; padding: 8px 0; }
  .controls { display: flex; gap: 14px; flex-wrap: wrap; align-items: center; margin-top: 8px; font-size: 13px; color: var(--muted); }
  label { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; color: var(--txt); }
</style>
</head>
<body>
<header>
  <h1>LuXeria 40C3 – Python Animation Live-Player</h1>
  <span class="badge" id="status">Verbinde …</span>
  <div class="controls" style="margin-top:0; margin-left:auto">
    <label><input type="checkbox" id="grid" checked> LED-Pixelraster</label>
    <label><input type="checkbox" id="noblur" checked> Kein Motion-Blur</label>
    <label><input type="checkbox" id="showtext" checked> „Luxeria“-Laufschrift</label>
    <label><input type="checkbox" id="showhdmi" checked> Pi HDMI-Display</label>
  </div>
</header>
<main>
  <div style="display:flex; flex-direction:column; gap:16px">
    <div class="panel screens">
      <div style="width:100%; text-align:center">
        <h2>Square LED-Matrix (Original 48 × 24 Pixel)</h2>
        <canvas id="sq" width="768" height="384"></canvas>
      </div>
      <div style="width:100%; text-align:center">
        <h2>Round LED-Ring (Original 110 × 9 Pixel, abgerollt)</h2>
        <canvas id="rg" width="880" height="72"></canvas>
      </div>
    </div>

    <div class="panel">
      <h2>LED-Hintergründe & Pixel-Videos (backgrounds/*.py)</h2>
      <div class="btns" id="bgbtns"></div>
    </div>

    <div class="panel">
      <h2>Sound- & Telefon-Clip-Animationen (luxeria/*.py + backgrounds/*.py)</h2>
      <div class="btns" id="clipbtns"></div>
    </div>
  </div>

  <div class="panel" id="hdmipanel" style="text-align:center">
    <h2>Raspberry Pi HDMI-Display (400 × 1280)</h2>
    <canvas id="hd" width="240" height="768"></canvas>
    <div style="margin-top:12px; text-align:left">
      <h2>Telefon-Simulator</h2>
      <button id="hookbtn" style="width:100%; font-weight:700; padding:9px">📞 Hörer abheben (Off-Hook)</button>
      <div class="keypad" id="keypad" style="margin:10px auto 0"></div>
    </div>
  </div>
</main>
<script>
const BGS = __BGS_JSON__;
const CLIPS = __CLIPS_JSON__;
const sqC = document.getElementById("sq"), sqX = sqC.getContext("2d");
const rgC = document.getElementById("rg"), rgX = rgC.getContext("2d");
const hdC = document.getElementById("hd"), hdX = hdC.getContext("2d");
const hdTmp = document.createElement("canvas"); hdTmp.width = 200; hdTmp.height = 640;
const hdTmpX = hdTmp.getContext("2d");
const hdImg = hdTmpX.createImageData(200, 640);

let curMeta = {};

async function sendCmd(qs) {
  await fetch("/cmd?" + new URLSearchParams(qs));
}

const bgBox = document.getElementById("bgbtns");
const autoBtn = document.createElement("button");
autoBtn.textContent = "▶ Auto-Zyklus (alle 30s)";
autoBtn.dataset.auto = "1";
autoBtn.onclick = () => sendCmd({ mode: "auto" });
bgBox.appendChild(autoBtn);

for (const name of BGS) {
  const b = document.createElement("button");
  b.textContent = name;
  b.dataset.bg = name;
  b.onclick = () => sendCmd({ bg: name });
  bgBox.appendChild(b);
}

const clipBox = document.getElementById("clipbtns");
for (const [id, label] of CLIPS) {
  const b = document.createElement("button");
  b.className = "clip";
  b.textContent = label;
  b.dataset.clip = id;
  b.onclick = () => sendCmd({ clip: id });
  clipBox.appendChild(b);
}

const kp = document.getElementById("keypad");
for (const k of ["1","2","3","4","5","6","7","8","9","*","0","#"]) {
  const b = document.createElement("button");
  b.textContent = k;
  if (/^[0-9]$/.test(k)) b.onclick = () => sendCmd({ dial: k });
  else b.disabled = true;
  kp.appendChild(b);
}

document.getElementById("hookbtn").onclick = () => sendCmd({ offhook: curMeta.offhook ? "0" : "1" });
document.getElementById("noblur").onchange = (e) => sendCmd({ noblur: e.target.checked ? "1" : "0" });
document.getElementById("showtext").onchange = (e) => sendCmd({ text: e.target.checked ? "1" : "0" });
document.getElementById("showhdmi").onchange = (e) => {
  document.getElementById("hdmipanel").style.display = e.target.checked ? "" : "none";
};

function drawMatrix(ctx, rgb, offset, cols, rows, zoom, grid) {
  ctx.fillStyle = "#050608";
  ctx.fillRect(0, 0, cols * zoom, rows * zoom);
  const pad = grid ? 1 : 0;
  const sz = zoom - pad;
  let i = offset;
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      ctx.fillStyle = `rgb(${rgb[i]},${rgb[i+1]},${rgb[i+2]})`;
      ctx.fillRect(x * zoom, y * zoom, sz, sz);
      i += 3;
    }
  }
}

function updateUI(m) {
  curMeta = m;
  document.getElementById("status").textContent =
    (m.mode === "clip" ? `Clip: ${m.clip}` : m.mode === "auto" ? "Auto-Zyklus" : `Background: ${m.bg}`) + ` (${m.into.toFixed(1)}s)`;
  const hb = document.getElementById("hookbtn");
  hb.textContent = m.offhook ? "☎️ Hörer auflegen (On-Hook)" : "📞 Hörer abheben (Off-Hook)";
  hb.className = m.offhook ? "active" : "";
  document.querySelectorAll("#bgbtns button").forEach((b) => {
    b.classList.toggle("active", (b.dataset.auto && m.mode === "auto") || (m.mode === "background" && b.dataset.bg === m.bg));
  });
  document.querySelectorAll("#clipbtns button").forEach((b) => {
    b.classList.toggle("active", m.mode === "clip" && b.dataset.clip === m.clip);
  });
}

let busy = false;
async function tick() {
  if (busy) return;
  busy = true;
  const wantHdmi = document.getElementById("showhdmi").checked ? "1" : "0";
  try {
    const res = await fetch("/frame.bin?hdmi=" + wantHdmi);
    const buf = await res.arrayBuffer();
    const view = new DataView(buf);
    const metaLen = view.getUint32(0, true);
    const bytes = new Uint8Array(buf);
    const meta = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + metaLen)));
    updateUI(meta);

    const grid = document.getElementById("grid").checked;
    let pos = 4 + metaLen;
    drawMatrix(sqX, bytes, pos, 48, 24, 16, grid);
    pos += 48 * 24 * 3;
    drawMatrix(rgX, bytes, pos, 110, 9, 8, grid);
    pos += 110 * 9 * 3;

    if (wantHdmi === "1" && pos + 200 * 640 * 3 <= bytes.length) {
      const d = hdImg.data;
      let j = 0;
      for (let p = 0; p < 200 * 640; p++) {
        d[j] = bytes[pos++];
        d[j + 1] = bytes[pos++];
        d[j + 2] = bytes[pos++];
        d[j + 3] = 255;
        j += 4;
      }
      hdTmpX.putImageData(hdImg, 0, 0);
      hdX.imageSmoothingEnabled = false;
      hdX.drawImage(hdTmp, 0, 0, hdC.width, hdC.height);
    }
  } catch (e) {}
  busy = false;
}

setInterval(tick, 42); // ~24 FPS
tick();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Interactive browser live player for all LuXeria 40C3 Python animations")
    ap.add_argument("--port", type=int, default=8765, help="Local HTTP port (default: 8765)")
    ap.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    args = ap.parse_args()

    sim = Simulator()
    page_bytes = (
        HTML_PAGE.replace("__BGS_JSON__", json.dumps(sim.bg_names))
        .replace("__CLIPS_JSON__", json.dumps(CLIP_TRIGGERS))
        .encode("utf-8")
    )

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlsplit(self.path)
            if parsed.path == "/":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page_bytes)))
                self.end_headers()
                self.wfile.write(page_bytes)
            elif parsed.path == "/frame.bin":
                qs = dict(urllib.parse.parse_qsl(parsed.query))
                pkt = sim.render_packet(want_hdmi=qs.get("hdmi", "1") == "1")
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(pkt)))
                self.end_headers()
                self.wfile.write(pkt)
            elif parsed.path == "/cmd":
                qs = dict(urllib.parse.parse_qsl(parsed.query))
                sim.set_state(qs)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, *args):
            pass

    try:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    print(f"LuXeria 40C3 Live-Player läuft auf: {url}")
    print("Beenden mit Ctrl+C.")
    if not args.no_open:
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")


if __name__ == "__main__":
    main()
