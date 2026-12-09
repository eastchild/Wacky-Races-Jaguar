"""Race with steering, sample the OP list's 16bpp objects. opsample.py ROM OUTDIR"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import jag, oplist


def main():
    rom, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    e = jag.Emu(os.path.abspath(rom))
    e.call('emu_run_frames', count=1200)
    for key, wait in (('c', 150), ('c', 300)):
        e.call('input_press', buttons=[key], frames=4)
        e.call('emu_run_frames', count=wait)
    e.call('input_press', buttons=['b'], frames=4)
    e.call('emu_run_frames', count=400)
    seq = [['b'], ['b', 'left'], ['b', 'right'], ['b', 'left'], ['b']]
    f = 0
    for btn in seq:
        e.call('input_set', buttons=btn)
        for k in range(12):
            e.call('emu_run_frames', count=10)
            f += 10
            ram = e.read(0, 0x10000)
            olp = struct.unpack('>I', e.read(0xc18ee, 4))[0]
            olp = ((olp & 0xffff) << 16 | olp >> 16) & 0xffffff
            ram = e.read(0, 0x100000)
            objs = [l for l in oplist.walk(ram, olp) if ' d=4 ' in l or ' d=3 ' in l]
            print(f, '+'.join(btn), ' | '.join(o.split(' ', 1)[1] for o in objs), flush=True)
            if k % 4 == 3:
                e.shot(os.path.join(out, 'f%04d.png' % f))
    e.close()


if __name__ == '__main__':
    main()
