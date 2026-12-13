"""stress_log.py PORT SECS OUT [centre|hit] [notp]: GDB companion of test/stress_batch.sh (Virtual Jaguar run with
--option virtualjaguar_gdb_stub=enabled --option virtualjaguar_gdb_port=PORT). ARCADE FUN: race 1 (Arkansas, slot 0)
warped to its line; race 2 (Missouri, slot 3): the player teleported 30 entries ahead of racer 5 (mid-pack, unless
notp), then polls the 32 racers' OP templates ($aeac0 + 32 k): LINK bits set (the 2026-12-13 bug: no player car /
HUD, doubled cars until the race's end) -> prints POLLUTED, the descriptors, racers (+$30 sequence, +$68 step)
and writes OUT_<addr>.bin dumps. Every 0.5 s: slot, lap, place, rival, racers' entries; SEQ when a racer plays a
cart sequence (GB crash / hit: +$30 >= $800000). centre: lateral 0; hit: lateral = the rival's (forces contacts)."""
import os, socket, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vj_gdb import pkt

RB = 0xb0440  # racer 0 (90_racers.py RBASE)
RV = 0x161e20  # road.s VARS
TMPL = 0xaeac0  # the racers' 32 OP templates (Burnout $89ee), 32 bytes apart


def main():
    port, secs, out = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    while True:
        try:
            s = socket.create_connection(('127.0.0.1', port))
            break
        except OSError:
            time.sleep(0.5)
    rd = lambda a, n: bytes.fromhex(pkt(s, b'm%x,%x' % (a, n)).decode())
    wr = lambda a, v, n: pkt(s, b'M%x,%x:%0*x' % (a, n, 2 * n, v & (1 << 8 * n) - 1))

    def rdb(a, n):
        b = b''
        while len(b) < n:
            b += rd(a + len(b), min(0x800, n - len(b)))
        return b

    tl, tp, done = 0, 'notp' in sys.argv, False
    try:
        while time.time() - t0 < secs:
            if rd(0x8b1e, 2) != b'\x4e\xb9':  # the race module's ISR (jsr mdraw) not loaded: menus
                continue
            lap, = struct.unpack('>h', rd(RB + 0x66, 2))
            slot, = struct.unpack('>H', rd(0x2052, 2))
            pos, = struct.unpack('>i', rd(RB + 0x24, 4))
            if lap == 0 and slot == 0 and 50 < pos >> 5 < 1000:
                wr(RB + 0x24, struct.unpack('>I', rd(0x20c4, 4))[0] - 150 * 32, 4)
            if lap == 0 and slot == 3:
                pb, = struct.unpack('>h', rd(RV + 162, 2))
                if pb == 0 and 'hit' in sys.argv:
                    wr(RB + 0x28, struct.unpack('>i', rd(RV + 140, 4))[0], 4)
                elif 'centre' in sys.argv:
                    wr(RB + 0x28, 0, 4)
                if not tp and pos >> 5 > 300:
                    e5, = struct.unpack('>i', rd(RB + 0xa4 * 5 + 0x24, 4))
                    wr(RB + 0x24, e5 + 30 * 32, 4)
                    tp = True
                    print('tp', flush=True)
            if lap == 0 and slot == 3 and not done and pos >> 5 > 200:  # (templates valid once racing)
                tb = rd(TMPL, 0x400)
                bad = [i for i in range(32) if struct.unpack('>I', tb[32 * i:32 * i + 4])[0] & 0x7ff]
                if bad:
                    done = True
                    print('POLLUTED', bad, flush=True)
                    lst = struct.unpack('>I', rd(0xbdd8, 4))[0]  # 10_cars' descriptor list
                    for i in bad:
                        d = struct.unpack('>I', rd(lst + 4 * i, 4))[0]
                        print(' desc', i, '%06x' % d, rd(d, 0x30).hex(), 'tmpl', tb[32 * i:32 * i + 16].hex(), flush=True)
                    b = rd(RB, 0xa4 * 8)
                    for k in range(8):
                        r = b[k * 0xa4:k * 0xa4 + 0xa4]
                        print(' racer', k, 'x', struct.unpack('>i', r[0x28:0x2c])[0], '+68', r[0x68:0x6c].hex(),
                              '+74', r[0x74:0x78].hex(), '+34', r[0x34:0x38].hex(), '+30', r[0x30:0x34].hex(), flush=True)
                    for a, n in ((RB, 0xa4 * 8), (0x161e00, 0x200), (0x20000, 0x8000)):
                        open(out + '_%x.bin' % a, 'wb').write(rdb(a, n))
            if time.time() - tl < 0.5:
                continue
            tl = time.time()
            es = [struct.unpack('>i', rd(RB + 0xa4 * k + 0x24, 4))[0] >> 5 for k in range(8)]
            sq = [struct.unpack('>I', rd(RB + 0xa4 * k + 0x30, 4))[0] for k in range(8)]
            if any(v >= 0x800000 for v in sq):
                print('SEQ', ['%x' % v for v in sq], flush=True)
            pl, = struct.unpack('>H', rd(0x6e4c2, 2))
            riv, = struct.unpack('>H', rd(RV + 138, 2))
            print('%6.1f slot %d lap %d pl %d riv %d %s' % (tl - t0, slot, lap, pl, riv, es), flush=True)
    except (EOFError, ConnectionError):
        pass


if __name__ == '__main__':
    main()
