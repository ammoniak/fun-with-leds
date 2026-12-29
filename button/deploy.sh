#!/bin/sh
# Compile the button program and copy it to the board: ./deploy.sh [port]
# Needs: pip install mpremote "mpy-cross==1.29.*"  (the board runs MicroPython 1.29)
set -eu
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python}
"$PYTHON" -m mpy_cross -march=rv32imc -o pushbutton.mpy pushbutton.py
"$PYTHON" -m mpremote connect "${1:-auto}" resume \
    cp button_secrets.py :button_secrets.py + cp pushbutton.mpy :pushbutton.mpy + cp main.py :main.py + reset
