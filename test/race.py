"""Boot a ROM in JagMCP, go through the GB menus to the first ARCADE FUN race (Arkansas; as
test/vj_script.py: 700 frames, then A x 8 every 154 frames) and take screenshots. JagMCP unpacks the
race module slowly: use a `build.py --raw` ROM.
race.py ROM OUTDIR [frames after the menus, comma separated] [--hold b] [--keys ...] [--ram F]
Screens: OUTDIR/sNNNN.png (NNNN = frames since the last menu key)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import jag


def main():
    a = sys.argv
    rom, out = a[1], a[2]
    shots = [int(x) for x in a[3].split(',')] if len(a) > 3 and not a[3].startswith('--') else [300, 600]
    ram = a[a.index('--ram') + 1] if '--ram' in a else None
    os.makedirs(out, exist_ok=True)
    e = jag.Emu(os.path.abspath(rom))
    e.call('emu_run_frames', count=700)
    for _ in range(8):  # intro skip, language, ARCADE, racer, challenge, course card
        e.call('input_press', buttons=['a'], frames=4)
        e.call('emu_run_frames', count=150)
    if '--hold' in a:
        e.call('input_set', buttons=[a[a.index('--hold') + 1]])
    keys = {}  # --keys "frame:b+left,frame:b": buttons held from that frame on
    if '--keys' in a:
        for k in a[a.index('--keys') + 1].split(','):
            f, b = k.split(':')
            keys[int(f)] = b.split('+')
    t = 8
    for f in shots:
        for kf in sorted(keys):
            if t < kf <= f:
                e.call('emu_run_frames', count=kf - t)
                t = kf
                e.call('input_set', buttons=keys[kf])
        e.call('emu_run_frames', count=f - t)
        t = f
        e.shot(os.path.join(out, 's%04d.png' % f))
        print(f, flush=True)
    if ram:
        open(ram, 'wb').write(e.read(0, 0x200000))
    e.close()


if __name__ == '__main__':
    main()
