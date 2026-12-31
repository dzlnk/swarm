#!/bin/bash
# tests/gui/shot.sh <sceny,po,przecinku> [rozmiary=1280x720] [folder=/tmp/gui]
# Np. tests/gui/shot.sh lobby,shop 1280x720,844x390  ->  /tmp/gui/lobby-1280x720.png
set -e
REPO=$(cd "$(dirname "$0")/../.." && pwd); OUT=${3:-/tmp/gui}; STAGE=$(mktemp -d); mkdir -p "$OUT"
mkdir -p "$STAGE/src/server" "$STAGE/src/client" "$STAGE/assets"
ln -s "$REPO/src/shared" "$STAGE/src/shared"; ln -s "$REPO/src/character" "$STAGE/src/character"
cp -r "$REPO/src/client/gui" "$STAGE/src/client/gui"
sed -i -E 's/^(\t(icons[0-9]|arenas|checker|studs|rays|glow) = )"[^"]*"/\1"sheet:\2"/' "$STAGE/src/client/gui/Icons.luau"
[ -n "$NO_SHEETS" ] && cp "$REPO/src/client/gui/Icons.luau" "$STAGE/src/client/gui/Icons.luau"
cp "$REPO/tests/gui/stub/"*.luau "$STAGE/src/client/"
[ -f "$REPO/assets/Gear.rbxmx" ] && [ -n "$GEAR" ] && cp "$REPO/assets/Gear.rbxmx" "$STAGE/assets/"
cp "$REPO/default.project.json" "$STAGE/"
cd "$STAGE"; J="$STAGE/out.json"; R=0
lune run "$REPO/tests/gui/preview.luau" "$REPO" "$1" "$J" "${2:-1280x720}" || R=$?
[ -f "$J" ] && node "$REPO/tests/gui/render.js" "$J" "$OUT" "$REPO"
rm -rf "$STAGE"; exit $R
