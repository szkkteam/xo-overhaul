#!/bin/sh
# sh src/bl.sh <script> [args]: Blender 5.3 in the background, only the lines that matter
A=C:/workspace/xenonauts-mods/art/xo_slice7_air/corsair; S=$1; shift; "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python $A/src/$S -- "$@" 2>&1 | grep -vE "^Blender|Saved:|Deprecat|use_nodes|^$|^ *$|Fra:|render  |bake  "
