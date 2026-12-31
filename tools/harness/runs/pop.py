"""Takes the first run out of queue.txt and prints it; loop.sh calls this. Waits as long as that run would reach into the hours of quiet.txt (the queue may be edited meanwhile).
A run that gave its turn back because of them (exit 75) comes to the front of the queue again."""
import importlib.util, os, re, sys, time
if len(sys.argv) > 1: sys.exit("no options: every call takes a line out")
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
spec = importlib.util.spec_from_file_location("run", os.path.join(here, "..", "run.py")); sys.path.insert(0, os.path.dirname(here)); run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
def read(): return open('queue.txt', encoding='utf-8').read().split('\n')
def write(lines): open('queue.new', 'w', encoding='utf-8', newline='\n').write('\n'.join(lines)); os.replace('queue.new', 'queue.txt')
def note(text): open('done.txt', 'a', encoding='utf-8', newline='\n').write(text + '\n')
def first(lines): return next((i for i, l in enumerate(lines) if '|' in l and not l.lstrip().startswith('#')), None)

done = [l for l in open('done.txt', encoding='utf-8').read().split('\n') if l.strip()] if os.path.exists('done.txt') else []
if len(done) > 1 and re.search(r' exit 75\b', done[-1]) and '|' in done[-2]:
    lines = read(); i = first(lines); lines.insert(len(lines) if i is None else i, done[-2]); write(lines); note('put back, quiet hours')
while not os.path.exists('stop'):
    lines = read(); i = first(lines)
    if i is None: break
    if lines[i].startswith('wait|'):  # wait|2026-12-23 23:45 : nothing behind this line starts earlier
        if time.time() < time.mktime(time.strptime(lines[i].split('|')[1].strip(), '%Y-%m-%d %H:%M')): time.sleep(20); continue
        lines.pop(i); write(lines); continue
    m = re.search(r'--minutes (\d+)', lines[i])
    if run.quiet(float(m[1]) if m else 25):
        # does not fit before the quiet hours: behind the wait line and all that is held there, so that a shorter one can use the time
        w = next((k for k, l in enumerate(lines) if k > i and l.startswith('wait|')), None)
        if w is None: time.sleep(20); continue
        end = next((k for k, l in enumerate(lines) if k > w and l.startswith('# FINAL')), len(lines))
        end = next((k for k, l in enumerate(lines) if k > w and l.startswith(f"# PLACE {lines[i].split('|')[1]}:")), end - 1)  # its own place, else the end
        line = lines.pop(i); lines.insert(end, line); write(lines); note('moved behind the quiet hours: ' + line.split('|')[1]); continue
    line = lines.pop(i); write(lines); note(line); print(line)
    break
