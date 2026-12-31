#!/bin/sh
# sh common/all.sh [plane...]: all pictures (raw layers must exist), entries, sheets; two planes at a time
cd C:/workspace/xenonauts-mods/art/xo_slice7_air; set -- ${@:-corsair lancer merlin contrail z1 awacs}
while [ $# -gt 0 ]; do for p in $1 $2 $3; do python common/pictures.py $p all > $p/tmp/log 2>&1 & done; wait; shift; [ $# -gt 0 ] && shift; [ $# -gt 0 ] && shift; done
python common/planes_json.py > /dev/null; for p in corsair lancer merlin contrail z1 awacs; do tail -1 $p/tmp/log; (cd common && python final_sheet.py $p); done; python common/user_sheet.py
