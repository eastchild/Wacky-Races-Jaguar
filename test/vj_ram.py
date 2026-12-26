"""vj_ram.py PORT SECONDS [options]: follows a Virtual Jaguar run through its GDB stub (test/vj.sh with
--option virtualjaguar_gdb_stub=enabled --option virtualjaguar_gdb_port=PORT) and logs every ~0.25 s:
the race (lap, player's entry, lateral, speed, crash timer, TIME, place), road.s (item, roulette,
turbo, shield, freeze, projectile), the result and the menu state. Options (act once the race runs):
  centre    keep the car on the road's centre (+$28 = 0, written as often as possible)
  lat=V     keep the car's lateral +$28 at V (as centre)
  item=N    give item N ready (HELD = N, ROUL = $80) whenever none is held
  stop=E    stop the car once it reaches entry E (and keep it there: GB comparisons)
  tout      TIME = 2 (the TIME-out rule)        warp   the player just before the line
  warp1     warp in the challenge's first course only ($2146 = 1)
  notime    TIME kept at 99 (long tests)
  alone     ENDURANCE: the player the last racer left (a win at the line)
  place=N   RESULT = N as soon as it is set (the place at the line)
  qual      RESULT = 2 (qualified)              cup    $2146 = 3 (the challenge's last course)
  tp        after a shot, opponent 1 is put 60 entries ahead, centred
  set=A:V[,A:V]  words written (hex) until the race's result is set (CHAL $2148, RACER $214e, CUPS $215c...)
Garbage values (lap -30584) = the race module is not loaded (menus)."""
RB = 0xb0440  # racer 0 (build.py RBASE: 90_racers.py moved the racer structs from $6ba0c)
import os, socket, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vj_gdb import pkt


def main():
    port, secs = int(sys.argv[1]), float(sys.argv[2])
    opt = dict((a.split('=') + [''])[:2] for a in sys.argv[3:])
    t0 = time.time()
    while True:
        try:
            s = socket.create_connection(('127.0.0.1', port))
            break
        except OSError:
            time.sleep(0.5)
    rd = lambda a, n: bytes.fromhex(pkt(s, b'm%x,%x' % (a, n)).decode())
    wr = lambda a, v, n=4: pkt(s, b'M%x,%x:%0*x' % (a, n, 2 * n, v & (1 << 8 * n) - 1))
    tl, stopped = 0, None
    try:
        while time.time() - t0 < secs:
            if 'centre' in opt:
                wr(RB + 0x28, 0)
            if 'lat' in opt:  # racer +$28 (GB lateral g = -(+$28) x 88 / EDGE: g -48 = 30161)
                wr(RB + 0x28, int(opt['lat']))
            if 'place' in opt and struct.unpack('>H', rd(0x2154, 2))[0] not in (0, 255, int(opt['place'])):
                wr(0x2154, int(opt['place']), 2)
            lap, = struct.unpack('>h', rd(RB + 0x66, 2))
            pos, = struct.unpack('>i', rd(RB + 0x24, 4))
            if lap == 0 and 'stop' in opt and int(opt['stop']) <= pos >> 5 < int(opt['stop']) + 300:
                stopped = stopped or pos
                wr(RB + 0xc, 0)
                wr(RB + 0x24, stopped)
            if time.time() - tl < 0.25:
                continue
            tl = time.time()
            r = rd(RB + 0x0, 0xa4)
            v = struct.unpack('>IHHHHHHHHHHiiHHH', rd(0x161e20, 38))
            res, = struct.unpack('>H', rd(0x2154, 2))
            g = struct.unpack('>4H', rd(0x2140, 8))
            print('%6.1f lap %d e %d x %d spd %d crash %d TIME %d pos %d | held %d roul %d boost %d bv %d sh %d fr %d '
                  'mt %d moff %d | result %d set %d 2140 %04x 2146 %d 2150 %04x cups %d' % (
                      tl - t0, lap, pos >> 5, struct.unpack('>i', r[0x28:0x2c])[0], struct.unpack('>i', r[0xc:0x10])[0],
                      struct.unpack('>h', r[0x6e:0x70])[0], struct.unpack('>H', rd(0x161e0c, 2))[0],
                      struct.unpack('>H', rd(0x6e4c2, 2))[0], v[2], v[3], v[5], v[6], v[7], v[8], v[9], v[13], res,
                      struct.unpack('>H', rd(0x2152, 2))[0], g[0], g[3],
                      *struct.unpack('>H10xH', rd(0x2150, 14))), flush=True)
            if lap != 0:
                continue
            if 'item' in opt and v[2] == 0:
                wr(0x161e26, int(opt['item']) << 16 | 0x80)
            if 'alone' in opt:  # ENDURANCE: the 7 others eliminated (road.s LEFT, OUTM)
                wr(0x161e20 + 68, 1, 2)
                wr(0x161e20 + 70, 0xfe, 2)
            if 'notime' in opt:
                wr(0x161e0c, 99, 2)
            if 'tout' in opt and struct.unpack('>H', rd(0x161e0c, 2))[0] > 2:
                wr(0x161e0c, 2, 2)
            if ('warp' in opt or 'warp1' in opt and g[3] == 1) and 50 < pos >> 5 < 1000:
                wr(RB + 0x24, struct.unpack('>I', rd(0x20c4, 4))[0] - 150 * 32)
            if 'qual' in opt and res not in (0, 2):
                wr(0x2154, 2, 2)
            if 'cup' in opt:
                wr(0x2146, 3, 2)
            for av in filter(None, opt.get('set', '').split(',') if res == 0 else ()):
                wr(*(int(x, 16) for x in av.split(':')), 2)
            if 'tp' in opt and v[9] > 30:
                wr(RB + 0xc8, pos + 60 * 32)
                wr(RB + 0xcc, 0)
    except (ConnectionError, EOFError):
        pass


if __name__ == '__main__':
    main()
