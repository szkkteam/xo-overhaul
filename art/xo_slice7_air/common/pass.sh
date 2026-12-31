#!/bin/sh
# sh common/pass.sh <plane> [body|cons] [samples]
A=C:/workspace/xenonauts-mods/art/xo_slice7_air; "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" --background --factory-startup --python-exit-code 1 --python $A/common/passes.py -- "$@" 2>&1 | grep -E "Error|error|File |line [0-9]|FIT|GPU|CPU|DONE" | grep -vE "Deprecat|Saved"
