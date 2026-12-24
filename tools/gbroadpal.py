"""GB road colours -> build/gbroadpal/palK.json (K = location 0-8). The GB recolours its road per
screen line by the line's place on the course (fixed in the world: a stopped car sees no change):
a 40-step colour ramp on most courses (New York, Michigan, Alaska's ice bands...) and sections
(Arkansas's dirt stretches, Hawaii's sand) set by the segments' byte 3. Measured in the location's
ARCADE course (raced from build/gb_race.state as tools/gbground.py, A held, car centred, sprites
off): every frame the 3 road colours at line 138 (x 50-109), at data step q = P - DELAY (P = the
car's step: segment * 120 + C1D6). Tables by majority (P glitches by +-120 when the segment pointer
moves before the step: harmless for the 40-step ramp, outvoted elsewhere):
  seg: "prev b3,b3,step" -> palette (previous and current segment's byte 3, step in the segment)
  ramp: q % 40 -> palette (the fallback)
  lines (LINES locations only): "y" -> palette of screen line y (LY0-143): New York and Michigan
    shade their road by screen line (a depth gradient: Michigan light far / dark near, New York black
    far / grey near) and barely by the course, so line 138's palettes fit no other line; measured in
    the first LFRAMES frames: the commonest exact set of 3 colours between the line's road edges (the
    flat road's, build/gbscene/screenK.png; hills and bends shift the road: outvoted)
  ground: "prev b3,b3,step" -> [r, g, b] the ground beside the road (line GLINE, columns GXS; data
    step P - GDELAY: that line is ~2 steps farther than LINE). The GB fades the ground as the road
    from the grass to the river / lava / ice over the surface segments (patches/20_tracks.py shore()).
palettes = [[r, g, b] x 3] darkest first. patches/20_tracks.py roadpal() reads it."""
import io, json, os
from collections import Counter, defaultdict
from pyboy import PyBoy
import gbrace, gbtracks
from gbground import SKIP

OUT = os.path.join(gbrace.BUILD, 'gbroadpal')
DELAY, LINE, XS, FRAMES = 118, 138, range(50, 110), 16000
GDELAY, GLINE, GXS = 116, 134, (0, 1, 2, 157, 158, 159)  # the last lines the road leaves x 0 free
LINES, LY0, LFRAMES = (4, 5), 96, 3000
NOROAD = (0, 0, 0), (160, 200, 232), (248, 248, 248)  # in every location at the course's end: not a road (a stripe on Hawaii's)


def columns(k):
    """Per screen line LY0-143: the columns sampled for its palette (see lines): inside the road."""
    from PIL import Image
    im = Image.open(os.path.join(gbrace.BUILD, 'gbscene', 'screen%d.png' % k)).convert('RGB')
    out = {}
    for y in range(LY0, 144):
        xs = [x for x in range(160) if im.getpixel((x, y)) != im.getpixel((0, y))]
        a, b = (min(xs), max(xs)) if xs and min(xs) > 0 else (0, 159)
        out[y] = range(a + 1, b)
    return out


def run(k):
    d = open(os.path.join(gbrace.BUILD, 'gbtrack', 'arcade%d.bin' % k), 'rb').read()
    b3 = lambda s: d[4 * s + 3] if 0 <= 4 * s + 3 < len(d) else -1
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb').read()))
    m = p.memory
    m[0xC1A0] = 6 + 3 * gbtracks.ARCADE.index(k)
    p.register_file.PC = 0x3DB8
    seg, ramp, pals, gnd = defaultdict(Counter), defaultdict(Counter), [], defaultdict(Counter)
    cols, lc = columns(k) if k in LINES else {}, defaultdict(Counter)
    last, still = -1, 0
    for f in range(SKIP + FRAMES):
        if f < SKIP - 100 and f % 40 in (0, 8):
            (p.button_press if f % 40 == 0 else p.button_release)('a')
        elif f == SKIP - 100:
            p.button_press('a')
        for a in range(0xC1E2, 0xC1E7):
            m[a] = 0
        m[0xC52A] = 0x99  # TIME
        m[0xFF40] &= ~0x02  # sprites off
        P = ((m[0xC1D7] | m[0xC1D8] << 8) - 0xCC00) // 4 * 120 + m[0xC1D6]
        p.tick(1, f >= SKIP)
        if f < SKIP:
            continue
        still = still + 1 if P == last else 0
        last = P
        if still > 300:  # the course is over (FINISH: the car stops)
            break
        im = p.screen.image.convert('RGB')
        if cols and f < SKIP + LFRAMES and P - DELAY >= 120:
            for y, xs in cols.items():
                c = tuple(sorted({im.getpixel((x, y)) for x in xs}, key=sum))
                if len(c) == 3:
                    lc[y][c] += 1
        cs = sorted({im.getpixel((x, LINE)) for x in XS}, key=sum)
        g, ng = Counter(im.getpixel((x, GLINE)) for x in GXS).most_common(1)[0]
        qg = P - GDELAY
        if ng >= 4 and qg >= 120:  # most columns agree: not the road (a bend may cover one side)
            gnd['%d,%d,%d' % (b3(qg // 120 - 1), b3(qg // 120), qg % 120)][g] += 1
        if len(cs) != 3:
            continue  # bridge planks, a black line, a transition mid-line
        q = P - DELAY
        if q < 120:
            continue
        c = tuple(map(tuple, cs))
        if c == NOROAD:
            continue
        if c not in pals:
            pals.append(c)
        s = q // 120
        seg['%d,%d,%d' % (b3(s - 1), b3(s), q % 120)][pals.index(c)] += 1
        ramp[q % 40][pals.index(c)] += 1
    p.stop(False)
    return {'palettes': [list(map(list, c)) for c in pals],
            'seg': {kk: v.most_common(1)[0][0] for kk, v in seg.items()},
            'ramp': [ramp[i].most_common(1)[0][0] if ramp[i] else 0 for i in range(40)],
            'ground': {kk: list(v.most_common(1)[0][0]) for kk, v in gnd.items()},
            'lines': {str(y): list(map(list, v.most_common(1)[0][0])) for y, v in lc.items()}}


def main():
    import sys
    os.makedirs(OUT, exist_ok=True)
    for k in ([int(a) for a in sys.argv[1:]] or range(9)):
        r = run(k)
        json.dump(r, open(os.path.join(OUT, 'pal%d.json' % k), 'w'))
        print('gbroadpal: location %d, %d palettes, %d segment keys' % (k, len(r['palettes']), len(r['seg'])))


if __name__ == '__main__':
    main()
