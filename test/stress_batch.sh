#!/bin/sh
# stress_batch.sh SEED0 OUTDIR [ROM]: 8 Virtual Jaguar runs in parallel (seeds SEED0..SEED0+7, ~2.5 min) hunting
# rare race bugs: GB menus -> ARCADE FUN Arkansas (warped to its line) -> Missouri, mid-pack (test/stress_log.py),
# random human-like input (B held, Left / Right, A fires) to frame 7000. Per seed in OUTDIR: xN.log (stress_log:
# POLLUTED = OP template corrupted, SEQ = a cart crash / hit sequence played), xN.0.png (last frame). Prints per
# seed HUD / NO HUD (the BONUS label's magenta in the last frame), then the POLLUTED count.
# Example: for b in 300 308 316; do sh test/stress_batch.sh $b /tmp/st; done
P="$LOCALAPPDATA/Programs/Python/Python312/python.exe"
T="$(cd "$(dirname "$0")" && pwd)"
O="$2"
ROM="${3:-$T/../build/wacky.j64}"
mkdir -p "$O"
for i in 0 1 2 3 4 5 6 7; do sd=$(($1+i))
 K=$("$P" -c "
import random; r=random.Random($sd)
k='b:900,a:4,b:150,a:4,b:150,a:4,b:150,a:4,b:150,a:4,b:150,b:500'
for _ in range(80):
    k+=',%s:%d'%(r.choice(['b','b+left','b+right','b','a+b','b+left','b+right','']), r.randint(8,60))
print(k)")
 "$P" "$T/vj_script.py" "$O/x$sd.json" "$K" > /dev/null
 g=$((49000+sd%1000)); n=$((47000+sd%1000))
 "$P" "$T/stress_log.py" $g 200 "$O/x$sd" > "$O/x$sd.log" 2>&1 &
 sh "$T/vj.sh" $n 7000 "$O/x$sd" "$O/x$sd.json" "$ROM" "--option virtualjaguar_gdb_stub=enabled --option virtualjaguar_gdb_port=$g" &
done; wait
"$P" -c "
from PIL import Image
for sd in range($1,$1+8):
    im=Image.open(r'$O/x%d.0.png'%sd).convert('RGB')
    n=sum(1 for x in range(150,205) for y in range(0,16) if (lambda p: p[0]>180 and p[2]>180 and p[1]<120)(im.getpixel((x,y))))
    print(sd, 'HUD' if n>20 else 'NO HUD', n)"
echo POLLUTED: $(grep -l POLLUTED "$O"/x*.log 2>/dev/null | wc -l) runs
