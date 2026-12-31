"""The Corsair for the shared scripts in ../common (clay.py, render.py): same parts as the other five planes. Model: build_corsair.py."""
import os, importlib.util
from kit import *
_s = importlib.util.spec_from_file_location('build_corsair', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_corsair.py')); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)
NAMES = {'guns': 'loads_guns', 'missiles': 'loads_missiles', 'canopy': 'mv_canopy', 'flap_in': 'mv_flap_in', 'flap': 'mv_flap', 'aileron': 'mv_aileron', 'elevator': 'mv_elevator', 'rudder_L': 'mv_rudder_L', 'rudder_R': 'mv_rudder_R', 'bay_doors': 'mv_bay', 'gear_doors': 'mv_gear'}
def build(): return {NAMES.get(n, n): o for n, o in C.build().items()}
