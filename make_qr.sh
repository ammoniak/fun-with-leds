#!/bin/sh
# Write qr_code.txt: the 21x21 QR code shown on the square display, then the link (needs qrencode).
# Usage: ./make_qr.sh https://is.gd/abc123
set -eu
[ $# -eq 1 ] || { echo "usage: $0 <short link>" >&2; exit 2; }
out="$(dirname "$0")/qr_code.txt"

case "$1" in
    *://*/*) rest=${1#*://}; path="/${rest#*/}"; base=${1%"$path"} ;;
    *://*)   path=""; base=$1 ;;
    *)       echo "the link must start with http:// or https://" >&2; exit 2 ;;
esac
# Scheme and host are case-insensitive, and upper case takes less room. The path stays as it is.
url="$(printf %s "$base" | tr '[:lower:]' '[:upper:]')$path"

for level in M L; do  # prefer the stronger error correction if the link fits
    if code=$(qrencode -v 1 --strict-version -l "$level" -m 0 -t ASCII -o - "$url" 2>/dev/null); then
        printf '%s\n' "$code" "$url" > "$out"
        echo "wrote $out: $url (error correction $level)"
        exit 0
    fi
done
echo "could not create a 21x21 code for $url (link too long, or qrencode missing)" >&2
exit 1
