#!/bin/bash
# Plays the lines of queue.txt one after the other, one run waiting at a time; the file may change meanwhile. Ends after an hour without a line, or on a file `stop` (after the run that is going on).
# A line: <mod>|<profile>|<timeout per script>|<more options or ->|script script ...   (put --go-on into the options: without it a thrown command in the first script ends the batch)
# Whatever a run does, the next line comes: its exit code is only written down (75 = quiet hours, pop.py puts the line back). Change this file only by replacing it (mv): bash reads it while it runs.
H=C:/workspace/xenonauts-mods/tools/harness
DLL=tools/harness/next11/XoAutoTest.dll   # for lines without --dll
cd C:/workspace/xenonauts-mods || exit 1
while [ -e "$H/runs/stop" ]; do sleep 2; done   # the loop before this one ends first
idle=0
while [ ! -e "$H/runs/stop" ] && [ "$idle" -lt 120 ]; do
  line=$(python "$H/runs/pop.py" | tr -d '\r')
  if [ -z "$line" ]; then idle=$((idle+1)); sleep 30; continue; fi
  idle=0
  IFS='|' read -r mod profile timeout more scripts <<< "$line"
  if [ -z "$mod" ] || [ -z "$profile" ] || [ -z "$scripts" ]; then echo "$(date +%H:%M) bad line, left out: $line" | tee -a "$H/runs/done.txt"; continue; fi
  a=(); [ "$more" != "-" ] && a+=($more)
  for s in $scripts; do a+=(--script "$s.txt"); done
  n=1; while [ -e "$H/xo_${profile}_run$n.out" ]; do n=$((n+1)); done
  out="$H/xo_${profile}_run$n.out"
  python tools/harness/run.py --mod "$mod" --dll "$DLL" --profile "$profile" --timeout "$timeout" "${a[@]}" --lines 3000 > "$out" 2>&1 < /dev/null
  code=$?
  said=$(grep -a 'scripts passed' "$out" | tail -1); [ -z "$said" ] && said="no result: $(tail -1 "$out" | cut -c1-200)"
  echo "$(date +%H:%M) $profile run$n exit $code $said" | tee -a "$H/runs/done.txt"
  [ "$code" -ne 0 ] && sleep 10
done
rm -f "$H/runs/stop"; echo loop ended
