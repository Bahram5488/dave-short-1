#!/bin/bash
# Resumable: finished frames are skipped. Usage: render_all.sh PYTHON FRAMEROOT
cd "$(dirname "$0")"; PY=$1; OUT=$2
split(){ python3 - "$1" "$2" <<'P'
import sys
F=set()
for p in sys.argv[1].split(','):
    a,_,b=p.partition('-'); b,_,s=(b or a).partition(':'); F|=set(range(int(a),int(b)+1,int(s or 1)))
print(','.join(map(str,sorted(F)[int(sys.argv[2])::4])))
P
}
go(){ for k in 0 1 2 3; do SCENE=$1 $PY -W ignore scenes.py $OUT/$1 540 $2 $(split $3 $k) 1 2>&1 | grep --line-buffered -E '^FRAME|Error:|line [0-9]' | sed -u "s/^/$1 /" & done; wait; echo "DONE $1 $(ls $OUT/$1 | grep -vc tmp)"; }
go street 24 1-37:3,38-48,49-190:3,192
go fridge 24 1-190:3,192
go tap 24 1-109:3,110-113,114-126:3,127-150,151-160:3,162-186,187-190:3,192
go phone 24 1-91:3,93-119,120-123:3,124-128,129-147:3,148-152,153-189:3,192
go candle 24 1-238:3,240
go stars 14 1-240
