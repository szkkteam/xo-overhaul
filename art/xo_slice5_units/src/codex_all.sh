#!/bin/sh
# one gpt-6.3-astra look-and-improve pass per unit, in parallel; needs briefs/review_<unit>.md and renders/review/<unit>_v1.png
cd C:/workspace/xenonauts-mods; B=art/xo_slice5_units
for u in "$@"; do python tools/art/codex_art.py $B/briefs/review_$u.md --model gpt-6.3-astra -i $B/renders/review/${u}_v1.png --out $B/briefs/review_$u.result.md > $B/tmp/codex_$u.txt 2>&1 & done; wait; for u in "$@"; do echo "$u: $(wc -c < $B/briefs/review_$u.result.md)"; done
