"""Race, then stop on accesses: watch.py ROM ADDR SIZE [access r|w|rw] [cpu] [count]
Prints the CPU state and trace at each hit."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import jag


def main():
    a = sys.argv
    rom, addr, size = a[1], int(a[2], 16), int(a[3], 0)
    acc = a[4] if len(a) > 4 else 'r'
    cpu = a[5] if len(a) > 5 else 'm68k'
    n = int(a[6]) if len(a) > 6 else 4
    e = jag.Emu(os.path.abspath(rom))
    e.call('emu_run_frames', count=1200)
    for key, wait in (('c', 150), ('c', 300)):
        e.call('input_press', buttons=[key], frames=4)
        e.call('emu_run_frames', count=wait)
    early = os.environ.get('EARLY')
    if not early:
        e.call('input_press', buttons=['b'], frames=4)
        e.call('emu_run_frames', count=500)
        e.call('input_set', buttons=['b', 'left'])
    else:
        e.call('input_set', buttons=['b'])
    e.call('debug_watchpoint_add', address=addr, size=size, access={'r': 'read', 'w': 'write', 'rw': 'readwrite'}[acc], cpu=cpu)
    for _ in range(n):
        r = e.call('emu_run_frames', count=int(os.environ.get('FR', '5')))
        print('RUN', json.dumps(r)[:300])
        print('STATE', json.dumps(e.call('cpu_get_state', cpu=cpu))[:600])
        t = e.call('debug_trace', count=12, cpu=cpu)
        print('TRACE', json.dumps(t)[:2500])
    e.close()


if __name__ == '__main__':
    main()
