#!/bin/sh
# Copy one model version into the Unity kit under its shipping name: sh to_kit.sh v2 (run from the repo root)
S=art/xo_enemies/brute/shield; K=unity/X2ModKit/Assets/Assets/xenonauts; G=groundcombat/item/weapon/alien/shield
mkdir -p $K/model/$G $K/texture/$G; cp $S/models/brute_shield_$1.fbx $K/model/$G/xo_brute_shield.fbx
python $S/src/ship_textures.py $1 $K/texture/$G/xo_brute_shield; ls $K/model/$G $K/texture/$G
