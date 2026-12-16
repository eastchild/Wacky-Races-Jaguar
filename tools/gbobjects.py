"""GB roadside objects -> build/gbobj/: objects.json + one PNG per object type and course.

Segment byte 2 (tools/gbtracks.py) selects a roadside object pattern (global table in ROM, the
same in every course: verified by forcing values of other courses). Each pattern is measured,
not decoded: in the race of build/gb_race.state, every segment's byte 2 is set to the value,
the timer (C52A) is frozen and the player kept on the road centre (C1E2-C1E6 = 0); the sorted
object list C6A2 (slots C6xx: bank, frame lo/hi, attr, x, y) is followed frame by frame.
Per object: position in the segment (step 0-119) when it passes, lateral offset
(x - 88) / (y - 110) at its lowest on-screen point (road perspective units: about +-2.6 =
just off the road), type and attr (bits 0-2 = OBJ palette).
Frames in ROM: frame pointer p (bank b): rom[p-1] = n sprites (8x16), word at p = tile data
(same bank, 32 bytes per sprite), then n (dy, dx) signed bytes. A type is a run of growing
frames (contiguous tiles, n not decreasing); it is named by its LAST (largest) frame.
Colours: the game sets OBJ palettes 0-4 every frame from the palette numbers at C801, C803 ...
C809 (2E:6F84) taken in the table 2E:71E1 (6 bytes: colours 1-3); an object's palette number
= C801 + 2 * (attr & 7) when it is lowest on screen.
Images: build/gbobj/o<bank>_<largest frame>_p<palette number>.png (a shape is used with
several palettes)."""
import io, json, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, '..', '..', 'Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc')
BUILD = os.path.join(HERE, '..', 'build')
OUT = os.path.join(BUILD, 'gbobj')
rom = open(ROM, 'rb').read()
RACER = {rom[0x4000 + 0x16e9 + 3 * i] for i in range(168)}  # 01:56e9: the cars' frames


def rd(b, a):
    return rom[b * 0x4000 + a - 0x4000]


def frame(b, p):
    """-> (n, tiles, [(dy, dx)])"""
    n = rd(b, p - 1)
    t = rd(b, p) | rd(b, p + 1) << 8
    s = lambda v: v - 256 if v > 127 else v
    return n, t, [(s(rd(b, p + 2 + 2 * i)), s(rd(b, p + 3 + 2 * i))) for i in range(n)]


def chain_end(b, p):
    """Largest frame of the type that frame p belongs to."""
    while True:
        n, t, _ = frame(b, p)
        q = p + 2 + 2 * n + 1
        if q + 2 > 0x8000:
            return p
        n2, t2, _ = frame(b, q)
        if not 1 <= n2 <= 8 or n2 < n or t2 != t + 32 * n:
            return p
        p = q


def race(v, frames=1500):
    """Objects passing in the forced-pattern race -> [(pos, lat, (bank, end frame), attr, palette number)]."""
    from pyboy import PyBoy  # here: build.py imports this module for frame(), image(), palette()
    p = PyBoy(ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(open(os.path.join(BUILD, 'gb_race.state'), 'rb'))
    for a in range(0xCC00, 0xD000, 4):
        if p.memory[a + 2]:
            p.memory[a + 2] = v
    p.button_press('a')
    live, done = {}, []
    for _ in range(frames):
        p.memory[0xC52A] = 0x99
        for a in range(0xC1E2, 0xC1E7):
            p.memory[a] = 0
        p.tick(1, False)
        m = p.memory
        pos = ((m[0xC1D7] | m[0xC1D8] << 8) - 0xCC00) // 4 * 120 + m[0xC1D6]
        seen, a = set(), 0xC6A2
        while m[a] and a < 0xC6B8:
            i = m[a]
            a += 1
            bk, lo, hi, attr, x, y = m[0xC600 + i:0xC600 + i + 6]
            if bk in RACER or y == 0:
                continue
            x = x - 0x100 if x >= 0xc0 else x  # OAM x wraps left of the screen
            ptr = lo | hi << 8
            t = live.get(i)
            if t and t['bank'] == bk and 0 <= ptr - t['last'] <= 0x20 and y >= t['xy'][-1][1] - 1:
                t['last'] = ptr
                t['pos'] = pos
                t['xy'].append((x, y))
                if 0 < x < 0xa8 and y > t['ylow']:
                    t.update(ylow=y, pal=m[0xC801 + 2 * (attr & 7)])
            else:
                if t:
                    done.append(t)
                live[i] = dict(bank=bk, last=ptr, attr=attr, pos=pos, xy=[(x, y)], ylow=0, pal=None)
            seen.add(i)
        for i in [i for i in live if i not in seen]:
            done.append(live.pop(i))
    p.stop(False)
    out = []
    for t in done:
        on = [(x, y) for x, y in t['xy'] if 0 < x < 0xa8 and y > 0x74]
        if len(t['xy']) >= 8 and on and t['pal'] is not None and t['pos'] >= 600:  # earlier segments: spawned before the change
            x, y = max(on, key=lambda q: q[1])
            out.append((t['pos'], (x - 0x58) / (y - 0x6e), (t['bank'], chain_end(t['bank'], t['last'])), t['attr'], t['pal']))
    return out


def pattern(v):
    """Objects per segment: [(step, lat, [bank, end frame], attr, palette number)], seen in >= 3 segments."""
    groups = {}
    for pos, lat, typ, attr, pal in race(v):
        groups.setdefault((lat < 0, typ), []).append((pos % 120, lat, attr, pal))
    pat = []
    for (_, typ), obs in groups.items():
        obs.sort()
        runs = [[obs[0]]]
        for o in obs[1:]:  # the same object in several segments: steps within 4
            if o[0] - runs[-1][-1][0] > 4:
                runs.append([])
            runs[-1].append(o)
        for r in runs:
            if len(r) >= 3:
                st, _, attr, pal = r[len(r) // 2]
                pat.append((st, round(sorted(o[1] for o in r)[len(r) // 2], 2), list(typ), attr, pal))
    return sorted(pat)


def palette(n, table=0x71e1):
    """Object palette n (ROM 2E:71E1, 6 bytes = colours 1-3; 2E:7337 on the courses with FF97 set,
    New York / Michigan) -> 4 RGB (colour 0 transparent)."""
    a = 0x2e * 0x4000 + table - 0x4000 + 6 * n
    cols = [(0, 0, 0)]
    for c in range(3):
        w = rom[a + 2 * c] | rom[a + 2 * c + 1] << 8
        cols.append(tuple((w >> s & 31) * 255 // 31 for s in (0, 5, 10)))
    return cols


def image(b, p, pal):
    """Frame (b, p) with a 4-colour palette (colour 0 transparent) -> RGBA image."""
    n, t, offs = frame(b, p)
    x0, y0 = min(d[1] for d in offs), min(d[0] for d in offs)
    w, h = max(d[1] for d in offs) - x0 + 8, max(d[0] for d in offs) - y0 + 16
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for i, (dy, dx) in enumerate(offs):
        for row in range(16):
            lo, hi = rd(b, t + 32 * i + 2 * row), rd(b, t + 32 * i + 2 * row + 1)
            for col in range(8):
                c = (lo >> (7 - col) & 1) | (hi >> (7 - col) & 1) << 1
                if c:
                    im.putpixel((dx - x0 + col, dy - y0 + row), pal[c] + (255,))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    values = set()
    courses = []
    for k in range(9):
        d = open(os.path.join(BUILD, 'gbtrack', 'course%d.bin' % k), 'rb').read()
        vs = {d[i + 2] for i in range(0, len(d), 4) if d[i + 2]}
        courses.append(sorted(vs))
        values |= vs
    pats = {'%02x' % v: pattern(v) for v in sorted(values)}
    for v, pat in pats.items():
        for st, lat, (b, p), attr, pal in pat:
            f = os.path.join(OUT, 'o%02x_%04x_p%02x.png' % (b, p, pal))
            if not os.path.exists(f):
                image(b, p, palette(pal)).save(f)
    json.dump(dict(patterns=pats, courses=courses), open(os.path.join(OUT, 'objects.json'), 'w'))


if __name__ == '__main__':
    main()
