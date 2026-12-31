#!/bin/sh
# sh common/bl.sh <plane> <views|all> [size]
A=C:/workspace/xenonauts-mods/art/xo_slice7_air; "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python $A/common/clay.py -- "$@" 2>&1 | grep -E "Error|error|File |line [0-9]|TRIS|DONE|    " | grep -vE "Deprecat|Saved"
