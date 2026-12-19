"""pause_quit.py [ROM]: ARCADE race quit through the pause (Burnout's quit = * + # on pad 1, race $a7fc,
also while paused) in Virtual Jaguar (headless, Neuro pad, GDB RAM). Cold boot -> ARCADE FUN Arkansas
(test/vj_script.py), ~900 frames of race (B held), Pause, * + # held 40 frames. Prints RAM changes:
RESULT $2154, ARCADE courses $2146, gbmenu ROADON ($146000 + 30: 1 = the title's road), Burnout's pause
flag $c1ab0, the player's lap. Check: paused, then back in the menus with RESULT 0, $2146 0 and ROADON 1
(gbmenu's title, no podium: gbmenu .arc). Last frame -> OUT.0.png (default: a temp dir). Exits 1 if the
check fails. ~90 s."""
import os, socket, struct, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vj_gdb import pkt

VJ = r'D:\source_codes\VirtualJaguar\virtualjaguar.exe'
RB = 0xb0440  # racer 0 (build.py RBASE)
NEURO, GDB, FRAMES = 47970, 47971, 4700


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'build', 'wacky.j64')
    out = tempfile.mkdtemp()
    recipe = os.path.join(out, 'pq.json')
    start = int(subprocess.run([sys.executable, os.path.join(HERE, 'vj_script.py'), recipe,
                                'b:900,pause:4,:90,star+hash:40,:1500'], check=True, capture_output=True, text=True).stdout)
    print('extra steps from frame %d, pause at ~%d' % (start, start + 900))
    neuro = subprocess.Popen([sys.executable, os.path.join(HERE, 'vj_neuro.py'), str(NEURO), recipe],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    vj = subprocess.Popen([VJ, '--headless', '--frames', str(FRAMES), '--neuro', 'ws://127.0.0.1:%d' % NEURO,
                           '--dump-frame', os.path.join(out, 'pq'), '--option', 'virtualjaguar_gdb_stub=enabled',
                           '--option', 'virtualjaguar_gdb_port=%d' % GDB, rom], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    paused = ok = False
    try:
        t0 = time.time()
        while True:
            try:
                s = socket.create_connection(('127.0.0.1', GDB))
                break
            except OSError:
                assert time.time() - t0 < 60, 'no GDB stub'
                time.sleep(0.5)
        w = lambda a: struct.unpack('>h', bytes.fromhex(pkt(s, b'm%x,2' % a).decode()))[0]
        last = None
        while vj.poll() is None:
            try:
                st = (w(0x2154), w(0x2146), w(0x14601e), w(0xc1ab0), w(RB + 0x66))
            except Exception:  # VJ closed the stub at its last frame
                break
            if st != last:
                print('t %5.1fs: RESULT %d  $2146 %d  ROADON %d  paused %d  lap %d' % ((time.time() - t0,) + st), flush=True)
                last = st
            paused |= st[3] == 1
            ok |= paused and st[:4] == (0, 0, 1, 0)
            time.sleep(0.25)
        vj.wait(timeout=600)
    finally:
        if vj.poll() is None:
            vj.kill()
        neuro.kill()
    print('last frame:', os.path.join(out, 'pq.0.png'))
    print('pause quit %s' % ('ok' if ok else 'FAILED'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
