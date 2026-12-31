"""Draw a few pages again and put only their pictures into the working mod, on one core; page templates stay as they are.   python art/xo_xenopedia/src/some.py xo_tank_hunter ..."""
import ctypes, os, shutil, sys; from pathlib import Path
ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(1 << (os.cpu_count() - 1))); ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / 'src')); import numpy as np; from PIL import Image; import pages as P
s = (H / 'src/install.py').read_text(encoding='utf-8'); exec(s[s.index('def light'):s.index('name = sys.argv[')])      # the same small form as install.py
for n in sys.argv[1:]:
    print(*P.put(n)); t = P.M / f'strategy/ui/research/{n}.png'; assert t.exists(), n; h = H / f'hangar/{n}.png'; q = H / f'tmp/{n}_small.png'; light(h if h.exists() else H / f'pages/{n}.png', q); shutil.copyfile(q, t); print('->', t)
