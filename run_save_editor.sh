#!/bin/sh
# GoF2 Remake Save Editor - Linux / Mac launcher. Run: sh run_save_editor.sh   (or make it executable once:
# chmod +x run_save_editor.sh, then ./run_save_editor.sh)
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
    exec python3 gof2_save_editor.py "$@"
elif command -v python >/dev/null 2>&1; then
    exec python gof2_save_editor.py "$@"
fi
echo "Python 3 is not installed. Install it with your package manager, for example:"
echo "  sudo apt install python3      (Ubuntu, Debian, Mint)"
echo "  sudo dnf install python3      (Fedora)"
echo "Then run this again."
exit 1
