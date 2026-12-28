#!/bin/sh
# Rebuilds game/art from the models. Usage: build.sh PYTHON OUT_DIR [part ...]
# PYTHON needs: bpy 5.3, numpy, scipy, opencv-python-headless, OpenEXR.
set -e
here=$(cd "$(dirname "$0")" && pwd); py=$1; out=$2; shift 2
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir -p "$out"
piece() { "$py" "$here/env.py" "$1" "$work/$2.exr" --paint "$out/$2.webp" --samples "$3" --scale "$4" --box $5 $6; }
for part in ${*:-lancer blade sentinel pillar ledge rock house hall floor ruins}; do
    case $part in
        lancer|blade|sentinel) "$py" "$here/sprites.py" "$part" "$out/$part.webp" ;;
        pillar|rock) piece $part $part 32 2 "850 440 220 250" --clear ;;
        ledge) piece ledge ledge 32 2 "740 510 440 140" --clear ;;
        house) piece house house 32 2 "720 390 480 320" --clear ;;
        hall) piece hall hall 32 2 "650 420 620 270" --clear ;;
        floor) piece floor,canopy floor 16 1.5 "0 0 1920 1200" ;;
        ruins) piece surround,frame_ground ruins 12 1.25 "-620 -330 3160 1860" --clear ;;
    esac
done
