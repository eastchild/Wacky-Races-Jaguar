"""arcade_check.py [ROM] [champ|race2]: automated check of build/wacky.j64 in Virtual Jaguar (headless, Neuro pad, GDB
RAM). Cold boot -> ARCADE FUN Arkansas (test/vj_script.py), B held, the car kept centred. Checks: the
GB countdown ran to its end (hud.s CDF = NCD); after a projectile shot (started in RAM as road.s use
does, early in the race), the first centred W is hidden when the car takes it, and not the object
before it (road.s find: the missile entry moved back past the W); the race's end sets RESULT (the
player is moved just before the line). champ: the first CHAMPIONSHIP race instead, the player moved
before the line at once: RESULT set, then gbmenu's points (SCORES $2170: the 8 places' 100 80 60 40 30
20 10 0, TOP3 $2160: 8 distinct GB ids). race2: ARCADE FUN's 2nd course (Missouri, after Arkansas
warped): its objects file in RAM holds each on-road object once (a stale MDRAW of the 1st race had
moved the missile entry during the load and doubled the 3rd W: road.s, user 2026-12-19). Prints
each check, exits 1 if one fails. ~1 min (race2 ~2 min)."""
RB = 0xb0440  # racer 0 (build.py RBASE: 90_racers.py moved the racer structs from $6ba0c)
import json, os, socket, struct, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vj_gdb import pkt

ROOT = os.path.join(HERE, '..')
VJ = r'D:\source_codes\VirtualJaguar\virtualjaguar.exe'
NEURO, GDB, NCD, SLOT = 47960, 47961, 214, 9  # SLOT: ARCADE Arkansas = slot 0 + 9 (road.s sidx)
# ports + 2 (champ) / + 4 (race2): the 3 modes can run at once (one port pair each emulator)
SLOT2 = 3 + 9  # ARCADE's 2nd course: Missouri (tools/gbtracks.py ARCADE)


def main():
    champ, race2 = 'champ' in sys.argv[1:], 'race2' in sys.argv[1:]
    rom = next((a for a in sys.argv[1:] if a not in ('champ', 'race2')), os.path.join(ROOT, 'build', 'wacky.j64'))
    need = ('result', 'points') if champ else ('objs',) if race2 else ('countdown', 'W', 'result')
    off = 2 * champ + 4 * race2
    road = json.load(open(os.path.join(ROOT, 'build', 'road.json')))
    w = next(r for r in sorted(road['roads'][SLOT]) if r[1] == 1 and r[2] == 0 and r[0] > 300)  # (e, kind, x, half, off, type)
    recipe = os.path.join(tempfile.mkdtemp(), 'arcade.json')
    subprocess.run([sys.executable, os.path.join(HERE, 'vj_script.py'), recipe,
                    'b:1000,:2068,a:4,:300,a:4,:200,b:3000' if race2 else 'b:6000'] + ['champ'] * champ, check=True, capture_output=True)
    neuro = subprocess.Popen([sys.executable, os.path.join(HERE, 'vj_neuro.py'), str(NEURO + off), recipe],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    vj = subprocess.Popen([VJ, '--headless', '--frames', '12000', '--neuro', 'ws://127.0.0.1:%d' % (NEURO + off),
                           '--option', 'virtualjaguar_gdb_stub=enabled', '--option', 'virtualjaguar_gdb_port=%d' % (GDB + off), rom],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = {}
    try:
        t0 = time.time()
        while True:
            try:
                s = socket.create_connection(('127.0.0.1', GDB + off))
                break
            except OSError:
                assert time.time() - t0 < 60, 'no GDB stub'
                time.sleep(0.5)
        rd = lambda a, n: bytes.fromhex(pkt(s, b'm%x,%x' % (a, n)).decode())
        wr = lambda a, h: pkt(s, b'M%x,%x:%s' % (a, len(h) // 2, h))
        shot = warped = False
        while time.time() - t0 < 400 and not all(k in ok for k in need):
            wr(RB + 0x28, b'00000000')  # centred
            lap, = struct.unpack('>h', rd(RB + 0x66, 2))
            e = struct.unpack('>i', rd(RB + 0x24, 4))[0] >> 5
            if race2:  # $2146: the challenge's course 1, 2...
                c = struct.unpack('>H', rd(0x2146, 2))[0]
                if lap == 0 and c == 1 and not warped and 50 < e < 1000:
                    wr(RB + 0x24, b'%08x' % (struct.unpack('>I', rd(0x20c4, 4))[0] - 100 * 32))
                    warped = True
                if lap == 0 and c == 2 and 600 < e < 700:  # before its first W (739)
                    b = b''.join(rd(road['objs'] + i, 0x200) for i in range(0, 0x600, 0x200))
                    f = [struct.unpack('>HB', b[i:i + 3]) for i in range(0, len(b) - 6, 6)]
                    f = f[:next(i for i, (fe, t) in enumerate(f) if fe >= 1000)]
                    want = [(r[0], r[5]) for r in road['roads'][SLOT2] if r[0] < 1000]
                    bad = [(o, f.count(o)) for o in want if f.count(o) != 1]
                    print('course 2 at entry %d: %d on-road objects, wrong counts (entry, type): count %s' % (e, len(want), bad))
                    ok['objs'] = bool(want) and not bad
                continue
            if lap != 0 or e > 20000:
                if warped and struct.unpack('>H', rd(0x2154, 2))[0]:
                    ok['result'] = True
                sc, top = struct.unpack('>8h', rd(0x2170, 16)), rd(0x2160, 8)
                if champ and ok.get('result') and any(sc):  # gbmenu champ has added this race's points
                    print('scores %s, places %s' % (sc, top.hex()))
                    ok['points'] = sorted(sc) == [0, 10, 20, 30, 40, 60, 80, 100] and len(set(top)) == 8
                continue
            if champ:  # warped until it holds (a write during the race's own position update is lost)
                end = struct.unpack('>I', rd(0x20c4, 4))[0]
                if 50 < e < (end >> 5) - 200:
                    wr(RB + 0x24, b'%08x' % (end - 100 * 32))
                    warped = True
                continue
            if 'countdown' not in ok and 300 < e < 5000:  # past the line: the flag has been shown
                cdf = struct.unpack('>H', rd(0x161e1a, 2))[0]
                print('countdown frame %d at entry %d' % (cdf, e))
                ok['countdown'] = cdf == NCD
            if not shot and 50 < e < w[0] - 300:  # a shot: MT 60, MK 0, MPOS = the player, MX 0
                wr(0x161e34, b'003c0000%08x00000000' % (e << 5))
                shot = True
                print('shot at entry %d' % e)
            if shot and 'W' not in ok and e > w[0] + 5:
                ents = [struct.unpack('>HBBh', rd(road['objs'] + w[4] + d, 6)) for d in (-12, -6, 0)]  # the missile entry moves forward: objects it passed sit 6 lower
                at = next(i for i in (1, 2) if ents[i][0] == w[0])
                ok['W'] = ents[at][1] == road['blank'] and ents[at - 1][1] != road['blank']
                print('W at entry %d: %s (before it: %s), %s, missile entry at %d (W table offset %d)' % (
                    w[0], ents[at], ents[at - 1], 'not moved' if at == 2 else 'moved -6',
                    struct.unpack('>H', rd(0x161e40, 2))[0], w[4]))
            if 'W' in ok and not warped:
                wr(RB + 0x24, b'%08x' % (struct.unpack('>I', rd(0x20c4, 4))[0] - 100 * 32))
                warped = True
        ok.setdefault('result', False)
    finally:
        vj.kill()
        neuro.kill()
    for k in need:
        print('%-10s %s' % (k, 'ok' if ok.get(k) else 'FAILED'))
    sys.exit(0 if all(ok.get(k) for k in need) else 1)


if __name__ == '__main__':
    main()
