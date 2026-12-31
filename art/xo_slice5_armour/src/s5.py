"""Slice 5 outfit work: the slice 3/4 tools (art/xo_armour_fox/src) pointed at this folder."""
import sys, json
from pathlib import Path
ART = Path(__file__).resolve().parents[1]; TMP = ART/'tmp'; OUT = ART/'textures'
FOX = ART.parent/'xo_armour_fox/src'; sys.path.insert(0, str(FOX))
import common
common.MESH = TMP/'mesh'
import paint
paint.TMP, paint.OUT = TMP, OUT
