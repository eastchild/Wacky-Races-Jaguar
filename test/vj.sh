#!/bin/sh
# vj.sh PORT FRAMES OUT recipe.json [ROM] [extra Virtual Jaguar options]  -> OUT.0.png (last frame)
# Runs Virtual Jaguar headless for FRAMES frames, pad input from test/vj_neuro.py on PORT (recipe:
# test/vj_script.py). For RAM access add: "--option virtualjaguar_gdb_stub=enabled --option
# virtualjaguar_gdb_port=N" and run test/vj_ram.py N meanwhile. Logs: OUT.neuro.log, OUT.vj.log.
P="$LOCALAPPDATA/Programs/Python/Python312/python.exe"
T="$(cd "$(dirname "$0")" && pwd)"
ROM="${5:-$T/../build/wacky.j64}"
"$P" "$T/vj_neuro.py" $1 "$4" > "$3.neuro.log" 2>&1 &
sleep 1
/d/source_codes/VirtualJaguar/virtualjaguar.exe --headless --frames $2 --neuro ws://127.0.0.1:$1 --dump-frame "$3" $6 "$ROM" > "$3.vj.log" 2>&1
wait
