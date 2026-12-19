"""GB race HUD -> build/gbhud/hud.json (+ preview.png). The HUD is made of OBJ sprites (8x16): read
from the race states of gbrace.py (racer N = build/gb_race[_N].state): OBJ palettes 5 (portrait, per
racer), 6 (ring, POS, TIME, speed) and 7 (BONUS), and the tiles (2 bits per pixel) of each element.
Measured (PyBoy, OAM): BONUS label bank1 d4 d6 d8 at (69,-6), BONUS value bank0 00 02 at (71,12),
portrait bank1 (6 tiles: 3 faces, sprite i = row i // 3, column i % 3, tile base + 2i: 2e:70c2) at x
14/22/30, y -1/15, LAP ring bank1 c4..d2 (4x2 tiles at (120,0)),
POS bank0 38+4(n-1) / 3a+4(n-1) at (4,31) / (12,31) ("n" / "/n"), LAST bank1 f6 f8, FIRST fa fc,
BONUS value = item icon bank0 4n 4n+2 (n = C529, 0 = "00"), TIME bank0 58+4d (tens, x 33) / 5a+4d (units, x 41) at y 31, speed bank1 da+2d at x 112/120/128,
y 32, then Km/h ee f0 (Mph f2 f4) at (140,32). The ring's dot is the RACE progress: 40 frames over
the whole race (tiles rewritten by the game), captured over a race of racer 0."""
import json, os, sys
from PIL import Image
import gbrace

OUT = os.path.join(gbrace.BUILD, 'gbhud')
RING = [(120 + 8 * (i % 4), 16 * (i // 4)) for i in range(8)]
NRING = 40


def tile(p, bank, t):
    raw = [p.memory[bank, 0x8000 + t * 16 + i] for i in range(32)]
    return [(raw[2 * r] >> (7 - c)) & 1 | ((raw[2 * r + 1] >> (7 - c)) & 1) << 1 for r in range(16) for c in range(8)]


def row_pal(p, n):
    """{(row, value): colour} of OBJ palette n, read on the screen under the HUD sprites using it:
    the game changes the OBJ palettes between lines (e.g. palette 6: white ring above row 31, green
    labels and red digits below), and the CGB palette registers do not read back in PyBoy."""
    from collections import Counter
    im = p.screen.image.convert('RGB')
    o = [p.memory[a] for a in range(0xFE00, 0xFEA0)]
    cols = {}
    for e in range(40):
        y, x, t, at = o[4 * e] - 16, o[4 * e + 1] - 8, o[4 * e + 2], o[4 * e + 3]
        if at & 7 != n or not -16 < y < 48:
            continue
        for i, v in enumerate(tile(p, at >> 3 & 1, t)):
            sx, sy = x + i % 8, y + i // 8
            if v and 0 <= sx < 160 and 0 <= sy < 48:
                cols.setdefault((sy, v), Counter())[im.getpixel((sx, sy))] += 1
    return {k: c.most_common(1)[0][0] for k, c in cols.items()}


def rgb(px, y0, pal):
    """Tile values -> colours at screen row y0 + r (nearest sampled row for that value, on the same
    side of row 31 where palette 6 changes); None = clear."""
    def col(y, v):
        ys = [k[0] for k in pal if k[1] == v and (k[0] < 31) == (y < 31)] or [k[0] for k in pal if k[1] == v]
        return list(pal[(min(ys, key=lambda k: abs(k - y)), v)])
    return [col(y0 + i // 8, v) if v else None for i, v in enumerate(px)]


def item(n):
    """Icon of item n held (C529 = n, C1F1 = $80 ready): the game sets OBJ palette 7 per item."""
    p = start(0)
    if n:
        p.memory[0xC529], p.memory[0xC1F1] = n, 0x80
    p.tick(3, True)
    out = [rgb(tile(p, 0, 4 * n + 2 * i), 12, row_pal(p, 7)) for i in range(2)]
    p.stop(False)
    return out


def tt(hud):
    """TIME TRIAL clock (GB 2e:713a, C530:C531 BCD min:sec): OBJ bank0 58+2d = digit d (x 4 12 /
    28 36), 6c = the colon (x 20), y 31; read in a TIME TRIAL race (title Down x3, racer, course)."""
    p = gbrace.boot()
    ev = {3730: 'a', 3900: 'down', 3960: 'down', 4020: 'down', 4200: 'a', 4450: 'a', 4700: 'a'}
    for n in range(1, 6500):
        if n in ev:
            p.button_press(ev[n])
        if n - 8 in ev:
            p.button_release(ev[n - 8])
        if n >= 3730:
            p.memory[0xCAD5] = 0xFF
        if n > 6450:  # 88:88 on screen: every colour of the digits sampled
            p.memory[0xC530] = p.memory[0xC531] = 0x88
        p.tick(1, n > 6490)
    p6 = row_pal(p, 6)
    top = lambda px: [None] * 56 + px[56:]  # rows 0-6 (a leftover label) are not seen on the GB
    hud['ttdig'] = [rgb(top(tile(p, 0, 0x58 + 2 * d)), 31, p6) for d in range(10)]
    hud['colon'] = [rgb(top(tile(p, 0, 0x6c)), 31, p6)]
    p.stop(False)


FACES = ((1, 0xa0), (5, 0xac), (8, 0xb8))  # place C52B shown -> face: 1-3, 4+, last / hurt (2e:70c2)


def faces(racer):
    """-> the racer's 3 faces, 6 x (x, y, colours) each: each one shown in the race (A held 600
    frames: 2e:70c2 runs from the start; C52B = the place, C52F = 0 there, by a hook), palette 5
    sampled with each."""
    p, por, pal, st = start(racer), [], {}, {}

    def force(_):
        if 'place' in st:
            p.memory[0xC52B], p.memory[0xC52F] = st['place'], 0
    p.hook_register(0x2e, 0x70c2, force, None)
    p.tick(600, False)
    for place, t0 in FACES:
        st['place'] = place
        p.tick(6, True)
        o = [p.memory[a] for a in range(0xFE00, 0xFEA0)]
        s = sorted((o[4 * e] - 16, o[4 * e + 1] - 8, o[4 * e + 2]) for e in range(40)
                   if o[4 * e + 3] & 0x0f == 0x0d and 0 < o[4 * e] < 64)
        assert [t for y, x, t in s] == [t0 + 2 * i for i in range(6)], (racer, place, s)
        assert [(x, y) for y, x, t in s] == [(14 + 8 * (i % 3), -1 + 16 * (i // 3)) for i in range(6)], s
        por.append(s)
        pal.update(row_pal(p, 5))
    out = [[[x, y, rgb(tile(p, 1, t), y, pal)] for y, x, t in s] for s in por]
    p.stop(False)
    return out


def start(racer):
    p = gbrace.boot()
    p.load_state(open(gbrace.state_path(racer), 'rb'))
    p.button_press('a')
    p.tick(2, True)
    return p


def main():
    os.makedirs(OUT, exist_ok=True)
    hud = dict(portrait=[])
    for r in range(8):  # the 8 GB racers (portrait by GB car, $214e)
        hud['portrait'].append(faces(r))
        if r == 0:
            p = start(r)
            p6, p7 = row_pal(p, 6), row_pal(p, 7)
            hud['bonus'] = [[69 + 8 * i, -6, rgb(tile(p, 1, 0xd4 + 2 * i), -6, p7)] for i in range(3)] +                            [[71 + 8 * i, 12, rgb(tile(p, 0, 2 * i), 12, p7)] for i in range(2)]
            # BONUS value = the held item's icon (C529 n: bank0 4n, 4n+2; n = 0: "00"), at (71,12) (79,12)
            hud['items'] = [item(n) for n in range(14)]
            hud['kmh'] = [rgb(tile(p, 1, t), 32, p6) for t in (0xee, 0xf0)]  # at x 140, 148
            hud['mph'] = [rgb(tile(p, 1, t), 32, p6) for t in (0xf2, 0xf4)]
            hud['speed'] = [rgb(tile(p, 1, 0xda + 2 * d), 32, p6) for d in range(10)]  # x 112 120 128
            hud['tens'] = [rgb(tile(p, 0, 0x58 + 4 * d), 31, p6) for d in range(10)]  # x 33
            hud['units'] = [rgb(tile(p, 0, 0x5a + 4 * d), 31, p6) for d in range(10)]  # x 41
            hud['posn'] = [rgb(tile(p, 0, 0x38 + 4 * n), 31, p6) for n in range(8)]  # "n" (index + 1), x 4
            hud['poss'] = [rgb(tile(p, 0, 0x3a + 4 * n), 31, p6) for n in range(8)]  # "/n", x 12
            hud['last'] = [rgb(tile(p, 1, t), 31, p6) for t in (0xf6, 0xf8)]
            hud['first'] = [rgb(tile(p, 1, t), 31, p6) for t in (0xfa, 0xfc)]
            ring, seen = [], set()
            for n in range(12000):  # one ring frame per change, in race order
                t = tuple(p.memory[1, 0x8000 + 0xc4 * 16 + i] for i in range(16 * 16))
                if t not in seen and len(ring) < NRING:
                    seen.add(t)
                    ring.append([rgb(tile(p, 1, 0xc4 + 2 * i), y, p6) for i, (x, y) in enumerate(RING)])
                p.tick(1, False)
            assert len(ring) == NRING, len(ring)
            hud['ring'] = ring
            p.stop(False)
    tt(hud)
    json.dump(hud, open(os.path.join(OUT, 'hud.json'), 'w'))
    preview(hud)


def preview(hud):
    """Racer 0's HUD at race start (POS LAST, TIME 89, speed 148, ring frame 0) for a visual check."""
    im = Image.new('RGB', (160, 48), (0, 0, 120))

    def put(x, y, px):
        for i, c in enumerate(px):
            if c and 0 <= y + i // 8 < 48:
                im.putpixel((x + i % 8, y + i // 8), tuple(c))
    for x, y, px in hud['bonus'] + hud['portrait'][0][2]:  # last place
        put(x, y, px)
    for (x, y), px in zip(RING, hud['ring'][0]):
        put(x, y, px)
    put(4, 31, hud['last'][0]), put(12, 31, hud['last'][1])
    put(33, 31, hud['tens'][8]), put(41, 31, hud['units'][9])
    if len(sys.argv) > 1:  # gbhud.py tt: the TIME TRIAL clock 12:34 instead
        for x, d in zip((4, 12, 28, 36), (1, 2, 3, 4)):
            put(x, 31, hud['ttdig'][d])
        put(20, 31, hud['colon'][0])
    for i, d in enumerate((1, 4, 8)):
        put(112 + 8 * i, 32, hud['speed'][d])
    put(140, 32, hud['kmh'][0]), put(148, 32, hud['kmh'][1])
    im.resize((640, 192), Image.NEAREST).save(os.path.join(OUT, 'preview.png'))


if __name__ == '__main__':
    if sys.argv[1:] == ['tt']:  # only the TIME TRIAL clock, into the existing hud.json
        h = json.load(open(os.path.join(OUT, 'hud.json')))
        tt(h)
        json.dump(h, open(os.path.join(OUT, 'hud.json'), 'w'))
        preview(h)
    else:
        main()
