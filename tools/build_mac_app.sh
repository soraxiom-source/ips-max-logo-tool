#!/bin/zsh
set -eu

root="${0:A:h:h}"
build="$root/.build-mac"
export PYTHONPATH="$root/src"
export PYINSTALLER_CONFIG_DIR="$build/cache"
mkdir -p "$build"

python="${1:-$root/.venv-mac/bin/python}"
"$python" -c 'import tkinter; assert tkinter.TkVersion >= 8.6, "Tk 8.6 or newer is required for the macOS GUI"'

exec "$python" -m PyInstaller \
    --noconfirm --windowed --name "SORAXIOM IPS MAX Toolkit" \
    --osx-bundle-identifier local.soraxiom.ipsmax-toolkit \
    --add-data "$root/src/ipsmax/gallery_assets:ipsmax/gallery_assets" \
    --distpath "$root/dist" --workpath "$build/work" --specpath "$build" \
    "$root/tools/ipsmax_app.py"
