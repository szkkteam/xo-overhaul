#!/bin/sh
# sh src/clay.sh <views> [size] -> tmp/clay/*.png
A=C:/workspace/xenonauts-mods/art/xo_big_machines/apc; "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python $A/src/clay.py -- $A/tmp/clay "$1" ${2:-700} 2>&1 | grep -E "Error|error|line [0-9]|TRIS|SIZE|DONE|assert"
