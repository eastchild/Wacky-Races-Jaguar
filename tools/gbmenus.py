"""Capture the GB menu screens (PyBoy) for the Jaguar menus (patches/30_menu.py).
gbmenus.py [password] -> build/gbmenu/{title0-4,racer0-6,chal0-2,cardK,cardAK,cardEK}.png (160x144 RGB).
Flow (English): language A at 3730, title (ARCADE..OPTIONS) from ~3800, A -> racer select,
A -> challenge select (FUN / SUPER / CRAZY, Right = next), A -> course card -> race.
Times are frames from power-on; the screens are taken once their slide/animation settled."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbrace
from PIL import Image

OUT = os.path.join(gbrace.BUILD, 'gbmenu')
LANG, TITLE_A, RACER_A = 3730, 3950, 4170


def run(events, shots):
    """events: [(frame, button)] (pressed 8 frames); shots: {frame: name} -> saves PNGs."""
    p = gbrace.boot()
    ev = {}
    for n, b in events:
        ev.setdefault(n, []).append(b)
    held = {}
    for n in range(1, max(shots) + 1):
        for b in ev.get(n, []):
            p.button_press(b)
            held[b] = n
        for b, t in list(held.items()):
            if n == t + 8:
                p.button_release(b)
                del held[b]
        if n >= LANG:
            p.memory[0xCAD5] = 0xFF  # everything unlocked (what the MUTTLEY cheat code sets)
        p.tick(1, n in shots)
        if n in shots:
            p.screen.image.convert('RGB').save(os.path.join(OUT, shots[n] + '.png'))
    p.stop(save=False)


def title_layers():
    """Title layers for cursor s (0-4): titleS_aK.png (screen) and titleS_bK.png (same frame, sprites
    off: background only), K = 0..39 (the selected item's colour cycle is 32 frames, the ground
    bands' 40)."""
    for s in range(5):
        for tag, nospr in (('a', False), ('b', True)):
            p = gbrace.boot()
            downs = {3900 + 60 * i for i in range(s)}
            for n in range(1, TITLE0 + 40):
                if n == LANG or n in downs:
                    p.button_press('a' if n == LANG else 'down')
                if n - 8 == LANG or n - 8 in downs:
                    p.button_release('a' if n - 8 == LANG else 'down')
                if nospr:
                    p.memory[0xFF40] = p.memory[0xFF40] & ~2  # LCDC: sprites off
                p.tick(1, n >= TITLE0)
                if n >= TITLE0:
                    p.screen.image.convert('RGB').save(os.path.join(OUT, 'title%d_%s%d.png' % (s, tag, n - TITLE0)))
            p.stop(save=False)


TITLE0 = 4200  # title layers: first captured frame (cursor settled)
BOOT = {'infogrames': (71, 394), 'warner': (394, 712)}  # GB boot logos (frames from power-on, with fades)


def boot_clips():
    """GB boot logos -> boot_NAME.png: their frames stacked vertically (160 x 144*n)."""
    p = gbrace.boot()
    frames = []
    for n in range(max(b for a, b in BOOT.values())):
        p.tick(1, True)
        frames.append(p.screen.image.convert('RGB').copy())
    p.stop(save=False)
    for name, (a, b) in BOOT.items():
        im = Image.new('RGB', (160, 144 * (b - a)))
        for i in range(a, b):
            im.paste(frames[i], (0, 144 * (i - a)))
        im.save(os.path.join(OUT, 'boot_%s.png' % name))


INTRO = 712  # GB intro (Mean Machine carrying the credit signs) from this frame, to the language sign
# frame indexes (from INTRO) of the 3 signs, VRAM stable within each: Hanna-Barbera, developers, the
# language sign sliding down (BG, SCY) while the Mean Machine drives below; then the static sign
PERIODS = [(8, 584), (591, 914), (919, 1056)]
VRAMAT = [300, 700, 1000]  # a frame of each period (its VRAM)
I_START, I_END = PERIODS[0][0], PERIODS[-1][1]


def intro():
    """GB intro credits -> intro.json + intro_sign0/1.png + intro_sprN.png. Measured (PyBoy): frame i
    = sky (one colour per line, static) + a sign = static BG map image shifted by the scroll registers
    of frame i-1 (VRAM is stable within each of PERIODS) + the sprites of the OAM
    of frame i-1 (8x16; drawn in reverse OAM order = OAM priority)."""
    import json
    from collections import Counter

    def run(nospr):
        p = gbrace.boot()
        fr, reg, oam, vram = [], [], [], {}
        for n in range(1, INTRO + I_END + 1):
            if nospr and n >= INTRO - 12:
                p.memory[0xFF40] = p.memory[0xFF40] & ~2
            p.tick(1, n >= INTRO)
            if n >= INTRO:
                fr.append(p.screen.image.convert('RGB').copy())
                reg.append((p.memory[0xFF42], p.memory[0xFF43], p.memory[0xFF4A] if p.memory[0xFF40] & 0x20 else 144))
                oam.append(bytes(p.memory[a] for a in range(0xFE00, 0xFEA0)))
                if n - INTRO in VRAMAT:
                    vram[n - INTRO] = [bytes(p.memory[bk, a] for a in range(0x8000, 0xA000)) for bk in (0, 1)]
        p.stop(save=False)
        return fr, reg, oam, vram
    A, reg, oam, vram = run(False)
    B = run(True)[0]
    rng = [i for a, b in PERIODS for i in range(a, b)]
    sky = [Counter(B[i].getpixel((x, y)) for i in rng[::5] for x in (0, 159)).most_common(1)[0][0] for y in range(144)]
    signs, pos = [], {}
    for k, (a, b) in enumerate(PERIODS):
        mp = {}
        for i in range(a, b):
            scy, scx = reg[i - 1][:2]
            new = {((x + scx) & 255, (y + scy) & 255): B[i].getpixel((x, y))
                   for y in range(144) for x in range(160) if B[i].getpixel((x, y)) != sky[y]}
            if len(B[i].getcolors(16) or range(16)) >= 4:  # skip the white flash frames (nearly uniform)
                mp.update(new)
        org = []
        for axis in (0, 1):  # origin = just after the widest empty gap (the sign is contiguous mod 256)
            used = sorted({q[axis] for q in mp})
            gaps = [((used[(j + 1) % len(used)] - used[j]) % 256, used[(j + 1) % len(used)]) for j in range(len(used))]
            org.append(max(gaps)[1])
        w = max((q[0] - org[0]) & 255 for q in mp) + 1
        h = max((q[1] - org[1]) & 255 for q in mp) + 1
        w = -(-w // 8) * 8
        im = Image.new('RGBA', (w, h))
        for (x, y), c in mp.items():
            im.putpixel(((x - org[0]) & 255, (y - org[1]) & 255), c + (255,))
        im.save(os.path.join(OUT, 'intro_sign%d.png' % k))
        signs.append(dict(w=w, h=h))
        for i in range(a, b):
            scy, scx, wy = reg[i - 1]
            gx, gy = (org[0] - scx) & 255, (org[1] - scy) & 255
            pos[i] = (k, gx - 256 if gx >= 160 else gx, gy - 256 if gy >= 144 else gy, wy)  # wy: window
            # (sky) from that line down hides the BG sign
    # sprites: tile images per (tile, attr), colours of (palette, value) read from the screen
    cols, keys, frames = {}, [], []
    for i in range(I_START, I_END):
        v0, v1 = vram[VRAMAT[max(k for k, (a, b) in enumerate(PERIODS) if i >= a)]]
        o = oam[i - 1]
        spr = []
        for e in range(40):
            y, x, t, at = o[4 * e:4 * e + 4]
            if y == 0 or y >= 160 or x == 0 or x >= 168:
                continue
            vb = v1 if at & 8 else v0
            px = []
            for r in range(16):
                rr = 15 - r if at & 0x40 else r
                lo, hi = vb[(t & 0xFE) * 16 + rr * 2], vb[(t & 0xFE) * 16 + rr * 2 + 1]
                for c in range(8):
                    bt = c if at & 0x20 else 7 - c
                    v = (lo >> bt) & 1 | ((hi >> bt) & 1) << 1
                    px.append(v)
                    sx, sy = x - 8 + c, y - 16 + r
                    if v and 0 <= sx < 160 and 0 <= sy < 144 and A[i].getpixel((sx, sy)) != B[i].getpixel((sx, sy)):
                        cols.setdefault((at & 7, v), Counter())[A[i].getpixel((sx, sy))] += 1
            key = (t & 0xFE, at & 0x6F, tuple(px))
            if key not in keys:
                keys.append(key)
            spr.append((keys.index(key), x - 8, y - 16))
        frames.append(dict(sign=pos.get(i), spr=spr[::-1]))
    for n, (t, at, px) in enumerate(keys):
        im = Image.new('RGBA', (8, 16))
        for j, v in enumerate(px):
            if v:
                im.putpixel((j % 8, j // 8), cols[(at & 7, v)].most_common(1)[0][0] + (255,))
        im.save(os.path.join(OUT, 'intro_spr%d.png' % n))
    json.dump(dict(sky=sky, signs=signs, nspr=len(keys), frames=frames),
              open(os.path.join(OUT, 'intro.json'), 'w'))


LANGS = 6  # ENGLISH FRANCAIS DEUTSCH NEDERLANDS ESPANOL ITALIANO (language sign, Down = next)


def languages():
    """Language sign, cursor on each language (static once the sign has landed): lang0-5.png. Per
    language L (Down x L, then A): racer select racerL_0-6.png and challenge select chalL_0-2.png
    (their headers and the scrolling racer text are translated; title menu, challenge and course
    names are not)."""
    for L in range(LANGS):
        downs = [(3300 + 40 * i, 'down') for i in range(L)]
        run(downs, {3700: 'lang%d' % L})
        run(downs + [(LANG, 'a'), (TITLE_A, 'a')] + [(4250 + 100 * j, 'right') for j in range(6)],
            {4240: 'racer%d_0' % L, **{4250 + 100 * j + 90: 'racer%d_%d' % (L, j + 1) for j in range(6)}})
        run(downs + [(LANG, 'a'), (TITLE_A, 'a'), (RACER_A, 'a'), (4400, 'right'), (4560, 'right')],
            {4390: 'chal%d_0' % L, 4550: 'chal%d_1' % L, 4710: 'chal%d_2' % L})


def modes():
    """Title menu modes (English unless said): TIME TRIAL course select tt0-8.png (Right = next course,
    slides ~150 frames), its header per language tthdrL.png (course 0), the course cards card0-8.png
    (through TIME TRIAL), and per language the OPTIONS sign: optL_exit (cursor on EXIT, the start:
    DIFFICULTY PRO, SPEED KMH), optL_diff / _kami / _baby (cursor on DIFFICULTY, Right = PRO ->
    KAMIKAZE -> BABY), optL_speed / _mph (SPEED, Right = KMH <-> MPH), optL_pass (PASSWORD)."""
    tt = [(LANG, 'a')] + [(3900 + 60 * i, 'down') for i in range(3)] + [(4200, 'a'), (4450, 'a')]
    run(tt + [(4700 + 160 * k, 'right') for k in range(8)],
        {4690: 'tt0', **{4700 + 160 * k + 150: 'tt%d' % (k + 1) for k in range(8)}})
    for k in range(9):
        run(tt + [(4700 + 160 * i, 'right') for i in range(k)] + [(4700 + 160 * k, 'a')],
            {4700 + 160 * k + 240: 'card%d' % k})
    for L in range(LANGS):
        lang = [(3300 + 40 * i, 'down') for i in range(L)] + [(LANG, 'a')]
        run(lang + [(3900 + 60 * i, 'down') for i in range(3)] + [(4200, 'a'), (4450, 'a')], {4690: 'tthdr%d' % L})
        opt = lang + [(3900 + 60 * i, 'down') for i in range(4)] + [(4200, 'a')]
        run(opt + [(4400, 'down'), (4500, 'right'), (4600, 'right'), (4700, 'right'), (4800, 'down'), (4900, 'right'),
                   (5000, 'right'), (5100, 'down')],
            {4390: 'opt%d_exit' % L, 4490: 'opt%d_diff' % L, 4590: 'opt%d_kami' % L, 4690: 'opt%d_baby' % L,
             4890: 'opt%d_speed' % L, 4990: 'opt%d_mph' % L, 5190: 'opt%d_pass' % L})


PW_X, PW_Y = 60, 104  # OPTIONS PASSWORD line (GB map $9b67): 7 cells of 8 px


def password():
    """OPTIONS PASSWORD letters (GB 01:714f: CAA2-CAA8 = 0-25, tiles $51 + letter): A on PASSWORD,
    the 7 cells set to each letter (frames with FF9E bit 3 set: the cursor's letter shown) ->
    pwglyph.png (RGBA 26 x 8 px wide, 8 high: the letter's pixels over the line's flat grey, which
    the screen already has; the same at every cell and in every language, checked 2026-12-17)."""
    ev = [(LANG, 'a')] + [(3900 + 60 * i, 'down') for i in range(4)] + [
        (4200, 'a'), (4400, 'down'), (4800, 'down'), (5100, 'down'), (5300, 'a')]
    p = gbrace.boot()
    held = {}
    for n in range(1, 5400):
        for b in [b for t, b in ev if t == n]:
            p.button_press(b)
            held[b] = n
        for b, t in list(held.items()):
            if n == t + 8:
                p.button_release(b)
                del held[b]
        p.tick(1, n == 5290)
        if n == 5290:
            blank = p.screen.image.convert('RGB').copy()
    out = Image.new('RGBA', (26 * 8, 8))
    for k in range(26):
        for a in range(0xCAA2, 0xCAA9):
            p.memory[a] = k
        on = 0
        while on < 3:
            p.tick(1, True)
            on = on + 1 if p.memory[0xFF9E] & 8 else 0
        im = p.screen.image.convert('RGB')
        for c in range(7):
            g = [im.getpixel((PW_X + 8 * c + x, PW_Y + y)) for y in range(8) for x in range(8)]
            b = [blank.getpixel((PW_X + 8 * c + x, PW_Y + y)) for y in range(8) for x in range(8)]
            g = [q + (255,) if q != r else (0, 0, 0, 0) for q, r in zip(g, b)]
            if c == 0:
                cell = g
            assert g == cell and len(set(b)) == 1, (k, c)
        for i, q in enumerate(cell):
            out.putpixel((8 * k + i % 8, i // 8), q)
    p.stop(save=False)
    out.save(os.path.join(OUT, 'pwglyph.png'))


RS_BANDS = {'pano': (49, 120), 'road': (120, 136), 'text': (136, 143)}  # GB rows of the scrolling bands
LOCKED = [1, 3, 5, 7]  # racers locked at first (GB unlock mask $CAD5 = $AA): Dastardly, Perfect, Army Surplus, Red Max
RS_IDLE = 70  # frames from a Right press to the new racer standing (the transition takes 66)


def racer_scene():
    """Racer select animations (GB measured): background = static BG (header, per language) + 3 bands
    scrolling left: scenery 0.5 px/frame and road 1 px/frame (both 256 px periodic), the racer's
    description 1 px/frame (periodic, ~1480 px); sprites: the portrait (static) and the car (4
    images, 48-frame cycle). A transition moves cars and portraits by 4 px/frame (tools: 30_menu).
    -> rs_pano.png / rs_road.png (256 + 168 px: wrap), rs_baseL.png, rs_carR_K.png (RGBA, the car
    frames cropped) + rs_porR.png, rs_textL_R.png (period + 168 px), rs.json (positions, car
    sequence, text start). Images R = 0-7: the 8 racers unlocked; R = 8 + i: racer LOCKED[i] as the
    GB shows it at first (silhouettes, a text telling how to unlock it)."""
    import json

    def runs(L, steps, take, nospr, lock=False):
        """language L; steps = racer index sequence (Right between); take(p, racer, frame) per frame;
        lock: the GB's own unlock mask (else all unlocked)."""
        p = gbrace.boot()
        lang = {3300 + 40 * i for i in range(L)}
        n = 0
        while n < 3955:
            n += 1
            if n == LANG or n in lang or n == TITLE_A:
                p.button_press('a' if n in (LANG, TITLE_A) else 'down')
            if n - 8 in (LANG, TITLE_A) or n - 8 in lang:
                p.button_release('a' if n - 8 in (LANG, TITLE_A) else 'down')
            if n >= LANG and not lock:
                p.memory[0xCAD5] = 0xFF
            p.tick(1, False)
        n0 = 4000
        for i, length in enumerate(steps):
            if i:
                p.button_press('right')
            for f in range(RS_IDLE + length if i else n0 - n + length):
                if i and f == 8:
                    p.button_release('right')
                if nospr:
                    p.memory[0xFF40] = p.memory[0xFF40] & ~2
                keep = f >= (RS_IDLE if i else n0 - n)
                p.tick(1, keep)
                if keep:
                    take(p, i, f - (RS_IDLE if i else n0 - n))
        p.stop(save=False)
    W = 160
    # sprites (English): 48 frames per racer, with and without sprites
    A, B, AL, BL = {}, {}, {}, {}
    for d, nospr, lock in ((A, False, False), (B, True, False), (AL, False, True), (BL, True, True)):
        runs(0, [520] + [48] * 7, lambda p, r, f, d=d: d.setdefault(r, []).append(p.screen.image.convert('RGB')), nospr, lock)
    for i, r in enumerate(LOCKED):
        A[8 + i], B[8 + i] = AL[r], BL[r]
    info = dict(cars=[], pors=[])
    for r in range(8 + len(LOCKED)):
        frames, seq = [], []
        for f in range(48):
            a, b = A[r][f], B[r][f]
            for part, (y0, y1) in (('car', (60, 136)), ('por', (0, 60))):
                px = [(x, y) for y in range(y0, y1) for x in range(W) if a.getpixel((x, y)) != b.getpixel((x, y))]
                x0, x1 = min(q[0] for q in px), max(q[0] for q in px) + 1
                ya, yb = min(q[1] for q in px), max(q[1] for q in px) + 1
                im = Image.new('RGBA', (-(-(x1 - x0) // 8) * 8, yb - ya))
                for x, y in px:
                    im.putpixel((x - x0, y - ya), a.getpixel((x, y)) + (255,))
                key = (part, x0, ya, im.tobytes())
                if part == 'car':
                    if key not in frames:
                        frames.append(key)
                    seq.append(frames.index(key))
                elif f == 0:
                    im.save(os.path.join(OUT, 'rs_por%d.png' % r))
                    info['pors'].append((x0, ya))
        cars = []
        for k, key in enumerate(frames):
            part, x0, ya, data = key
            for f in range(48):
                if seq[f] == k:
                    a, b = A[r][f], B[r][f]
                    px = [(x, y) for y in range(60, 136) for x in range(W) if a.getpixel((x, y)) != b.getpixel((x, y))]
                    x1, yb = max(q[0] for q in px) + 1, max(q[1] for q in px) + 1
                    im = Image.new('RGBA', (-(-(x1 - x0) // 8) * 8, yb - ya))
                    for x, y in px:
                        im.putpixel((x - x0, y - ya), a.getpixel((x, y)) + (255,))
                    im.save(os.path.join(OUT, 'rs_car%d_%d.png' % (r, k)))
                    cars.append((x0, ya))
                    break
        info['cars'].append(dict(pos=cars, seq=seq))
    # bands (English, sprites off, racer 0, 520 frames): scenery and road strips
    fr = B[0]
    for name in ('pano', 'road'):
        y0, y1 = RS_BANDS[name]
        strip, off = {}, 0
        for f, im in enumerate(fr):
            if f:  # the band moves right by 0 or 1 px per frame (measured): column x shows strip x - off
                prev = fr[f - 1].crop((0, y0, W, y1))
                cur = im.crop((0, y0, W, y1))
                if cur.crop((1, 0, W, y1 - y0)).tobytes() == prev.crop((0, 0, W - 1, y1 - y0)).tobytes() and                         cur.tobytes() != prev.tobytes():
                    off += 1
            for y in range(y0, y1):
                for x in range(W):
                    strip.setdefault((x - off) % 256, {})[y] = im.getpixel((x, y))
        out = Image.new('RGB', (256 + 168, y1 - y0))
        for x in range(256 + 168):
            for y in range(y0, y1):
                out.putpixel((x, y - y0), strip[x % 256][y])
        out.save(os.path.join(OUT, 'rs_%s.png' % name))
    # per language: base screen and the 7 texts (1 px/frame; period measured on English racer 0)
    MAXT = 6600  # capture per racer: the text's period (its own length, up to ~3900) must be found in it
    A0 = 500  # from there: the previous racer's text tail (after a transition) has gone
    y0, y1 = RS_BANDS['text']
    info['tper'] = []
    for L in range(LANGS):
        done = [os.path.join(OUT, 'rs_text%d_%d.png' % (L, r)) for r in range(8 + len(LOCKED))]
        if all(map(os.path.exists, done)):
            # shortcut: a language whose strips exist is not captured again (period = width - 168);
            # delete build/gbmenu/rs_text* after changing the capture
            info['tper'] += [Image.open(f).width - 168 for f in done]
            continue
        bands, lk = {}, {}
        runs(L, [MAXT] * 8, lambda p, r, f: bands.setdefault(r, []).append(p.screen.image.convert('RGB').crop((0, y0, W, y1)).tobytes()), False)
        runs(L, [MAXT if r in LOCKED else 1 for r in range(8)],
             lambda p, r, f: lk.setdefault(r, []).append(p.screen.image.convert('RGB').crop((0, y0, W, y1)).tobytes()), False, True)
        for i, r in enumerate(LOCKED):
            bands[8 + i] = lk[r]
        for r in range(8 + len(LOCKED)):
            bb = bands[r]
            T = next(t for t in range(200, MAXT - A0 - 300) if all(bb[f] == bb[f + t] for f in range(A0, A0 + 300, 7)))
            info['tper'].append(T)
            bands[r] = [Image.frombytes('RGB', (W, y1 - y0), b) for b in bb]
            strip = Image.new('RGB', (T + 168, y1 - y0))
            for f in range(A0, A0 + T):
                strip.paste(bands[r][f].crop((W - 1, 0, W, y1 - y0)), ((W - 1 + f) % T, 0))
            for x in range(T, T + 168):
                strip.paste(strip.crop((x - T, 0, x - T + 1, y1 - y0)), (x, 0))
            strip.save(os.path.join(OUT, 'rs_text%d_%d.png' % (L, r)))
        runs(L, [1], lambda p, r, f: p.screen.image.convert('RGB').save(os.path.join(OUT, 'rs_base%d.png' % L)), True)
    json.dump(info, open(os.path.join(OUT, 'rs.json'), 'w'))


SG0, SG1 = 8, 136  # sign select screens: the rows that scroll (below the header, above the ground strip = the window)
MAG = (255, 0, 255)


def run_frames(events, n0, n1, scx=None, mem=None):
    """Frames n0..n1-1 -> {n: (screen, sprite layer drawn at frame n+1 = the OAM at the end of n)}
    (screens with sprites; the GB alternates the sprites of crowded lines between frames: take even
    frames for the signs); scx: dict filled with SCX per frame; mem: {address: value} forced every frame."""
    import gbsprites
    p = gbrace.boot()
    ev = {}
    for n, b in events:
        ev.setdefault(n, []).append(b)
    held, out = {}, {}
    for n in range(1, n1):
        for b in ev.get(n, []):
            p.button_press(b)
            held[b] = n
        for b, t in list(held.items()):
            if n == t + 8:
                p.button_release(b)
                del held[b]
        if n >= LANG:
            p.memory[0xCAD5] = 0xFF
            for a, v in (mem or {}).items():
                p.memory[a] = v
        p.tick(1, n >= n0)
        if n >= n0:
            out[n] = (p.screen.image.convert('RGB').copy(), gbsprites.render(p)[0])
            if scx is not None:
                scx[n] = p.memory[0xFF43]
    p.stop(save=False)
    return out


def ndiff(a, b):
    pa, pb = a.load(), b.load()
    return sum(1 for y in range(a.height) for x in range(0, a.width) if pa[x, y] != pb[x, y])


SLIDES = {'fun': [(8, 128), (0, 64), (3, 128)], 'super': [(2, 128), (4, 128), (7, 64)]}  # (course, frames)
CRAZY = [6, 5, 1]  # CRAZY's courses (Oregon, Michigan, Hawaii) when unlocked
RT, R1 = 4900, 5600  # the capture's Right presses (sign select: FUN -> SUPER -> CRAZY)
MUT = (95, 136)  # rows of Muttley and his rope
BOX = (32, 32, 128, 88)  # the signs' picture (sign rows)


def signs():
    """Challenge and TIME TRIAL course select signs (Muttley pulls the next sign in on Right; rows
    SG0..SG1 scroll, the header above and the ground strip below stay) -> signs.json + sign_*.png.
    Rest: per TIME TRIAL course its sign (sign_ttK), per challenge its slide show (SLIDES: the course
    pictures, as measured in PyBoy; sign_funK, sign_superK) and CRAZY locked (sign_crazyL) or unlocked (its sign with the TIME TRIAL pictures pasted in the picture box).
    Transition (measured once, FUN -> SUPER, frames from the Right press + 2; the same for every sign):
    the old sign scrolls right 2 px a frame (SCX) to 80 px, then 4 px a frame out; the new one comes
    in from x -128 at 4 px a frame to 0, pulled by Muttley: per frame the sprite layer's rows MUT
    (Muttley and the rope) -> sign_trans.png (stacked crops)."""
    import json
    sel = [(LANG, 'a'), (TITLE_A, 'a'), (RACER_A, 'a')]
    scx = {}
    fr = run_frames(sel + [(RT, 'right'), (R1, 'right')], 4290, R1 + 420, scx)
    cut = lambda n: fr[n][0].crop((0, SG0, 160, SG1))
    tt = [Image.open(os.path.join(OUT, 'sign_tt%d.png' % k)).convert('RGB') for k in range(9)]
    # rest images: an even frame showing each slide-show picture (closest TIME TRIAL picture)
    def find(lo, hi, k):
        return next(cut(n) for n in range(lo + (lo & 1), hi, 2) if ndiff(cut(n).crop((24, 24, 136, 96)), tt[k].crop((24, 24, 136, 96))) < 400)
    for tag, lo, hi in (('fun', 4300, RT), ('super', RT + 200, R1)):
        for i, (k, d) in enumerate(SLIDES[tag]):
            find(lo, hi, k).save(os.path.join(OUT, 'sign_%s%d.png' % (tag, i)))
    # CRAZY locked (no blink: the two sprite sets are the same), and unlocked: its sign with the
    # TIME TRIAL pictures in the picture box (the same place on both signs)
    a = cut(R1 + 300)
    a.save(os.path.join(OUT, 'sign_crazyL.png'))
    for i, k in enumerate(CRAZY):
        im = a.copy()
        im.paste(tt[k].crop(BOX), BOX[:2])
        im.save(os.path.join(OUT, 'sign_crazy%d.png' % i))
    # transition FUN -> SUPER (Right at RT): SCX (read on even frames) scrolls the old sign right; then
    # it moves on 4 px a frame; the new sign's x is fitted on the rows above Muttley (even frames)
    B = Image.open(os.path.join(OUT, 'sign_super0.png')).convert('RGB')
    pb = B.load()
    ev = lambda n: n - (n & 1)
    t0 = next(n for n in range(RT, RT + 60) if scx[ev(n)])
    xas, xbs, sprs = [], [], []
    xa, phase2 = 0, False
    for n in range(t0, t0 + 140):
        if not phase2 and scx[ev(n)]:
            xa = (256 - scx[ev(n)]) & 255
        else:
            phase2 = True
            xa = None if xa is None or xa + 4 >= 160 else xa + 4
        xb = None
        if phase2:
            pv = cut(ev(n)).load()
            best = None
            for x0 in range(-160, 1, 2):
                xs = range(max(0, x0), 160 + x0, 2)
                if len(xs) < 20:  # 40 px of the sign at least
                    continue
                bad = sum(1 for y in range(0, BOX[1] - 1) for x in xs if pv[x, y] != pb[x - x0, y])
                r = bad / (len(xs) * (BOX[1] - 1))
                if best is None or r < best[1]:
                    best = (x0, r)
            if best and best[1] < 0.25:
                xb = best[0]
        xas.append(xa)
        xbs.append(xb)
        sprs.append(fr[n][1].crop((0, MUT[0], 160, MUT[1])))
    # the new sign: from its last good fit on, 4 px a frame up to 0 (the fit fails near landing)
    last = max(i for i, v in enumerate(xbs) if v is not None and v > -100)
    for i in range(last + 1, len(xbs)):
        xbs[i] = min(0, xbs[last] + 4 * (i - last))
    # keep Muttley and the rope only: drop the sprite pixels the signs' rest images explain (their
    # names and pictures are sprites too), so the crops fit any pair of signs
    pa = Image.open(os.path.join(OUT, 'sign_fun0.png')).convert('RGB').load()

    def own(x, y, c, xa, xb):
        y -= SG0
        return any(x0 is not None and 0 <= x - x0 < 160 and P[x - x0, y] == c for x0, P in ((xa, pa), (xb, pb)))
    trans, crops = [], []
    for i, (xa, xb, spr) in enumerate(zip(xas, xbs, sprs)):
        pts = [(x, y) for y in range(spr.height) for x in range(160) if spr.getpixel((x, y)) != MAG
               and not own(x, y + MUT[0], spr.getpixel((x, y)), xa, xb)]
        if len(pts) < 16:
            pts = []  # stray pixels (the rest images' small differences)
        if xb == 0 and not pts:
            break  # landed and Muttley gone
        if pts:
            x0, x1 = min(p[0] for p in pts) // 8 * 8, -(-(max(p[0] for p in pts) + 1) // 8) * 8
            y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts) + 1
            im = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
            for x, y in pts:
                im.putpixel((x - x0, y - y0), spr.getpixel((x, y)) + (255,))
            crops.append(im)
            trans.append([xa, xb, x0, MUT[0] + y0 - SG0, len(crops) - 1])
        else:
            trans.append([xa, xb, 0, 0, -1])
    strip = Image.new('RGBA', (max(c.width for c in crops), sum(c.height for c in crops)), (0, 0, 0, 0))
    y = 0
    for c in crops:
        strip.paste(c, (0, y))
        y += c.height
    strip.save(os.path.join(OUT, 'sign_trans.png'))
    json.dump({'sg': [SG0, SG1], 'trans': trans, 'crops': [[c.width, c.height] for c in crops], 'slides': SLIDES,
               'crazy': CRAZY}, open(os.path.join(OUT, 'signs.json'), 'w'))
    print('signs: transition %d frames, %d crops' % (len(trans), len(crops)))


TTREC = 0xCB0F  # GB TIME TRIAL records: 9 x (minutes, seconds) BCD, course order


def tt_signs(name='sign_tt%d.png', mem=None):
    """The 9 TIME TRIAL course signs at rest (even frames: both sprite sets) -> sign_ttK.png."""
    tt = [(LANG, 'a'), (3900, 'down'), (3960, 'down'), (4020, 'down'), (4200, 'a'), (4450, 'a')]
    fr = run_frames(tt + [(4700 + 200 * k, 'right') for k in range(8)], 4680, 4700 + 200 * 8 + 120, mem=mem)
    for k in range(9):
        fr[4690 + 200 * k][0].crop((0, SG0, 160, SG1)).save(os.path.join(OUT, name % k))


def tt_digits():
    """The signs with records k'(k % 6)(9 - k) (every digit in some place) -> sign_ttdK.png: the
    record digits' glyphs for gbmenu's own records (30_menu.py signsel)."""
    rec = [(k, (k % 6) << 4 | 9 - k) for k in range(9)]
    tt_signs('sign_ttd%d.png', {TTREC + 2 * k + i: v for k, r in enumerate(rec) for i, v in enumerate(r)})


FALLN = 200  # frames recorded from 8 before the TIME OVER / RETRY tune's start (the sign lands ~140 in)
WIPEPRE = 240  # retry 0: frames kept before the tune (the wipe from the race starts ~228 before)


def wipe(fr):
    """The GB's wipe from the race to the TIME OVER / RETRY gradient (fr: frames up to the gradient,
    the race first): a window of a 2-colour pattern (32 px periodic, from the window's left edge)
    slides in from the right, then both colours fade to white, white until the gradient -> wipe.png
    (the pattern, white = light) + wipe.json (per frame from the first: left edge e (0-159), light,
    dark colours). Asserted: every frame = the race left of e (not checked), the pattern from e."""
    import json
    import numpy as np
    full = next(f for f in fr if len(np.unique(f.reshape(-1, 3), axis=0)) == 2)
    c = np.unique(full.reshape(-1, 3), axis=0)
    m = (full == c[np.argmax(c.astype(int).sum(1))]).all(2)  # light
    assert (m[:, :128] == m[:, 32:]).all() and (m[:112] == m[32:]).all()

    def edge(f):
        for e in range(160):
            mm, r = m[:, :160 - e], f[:, e:]
            if mm.all() or not mm.any():
                continue
            lt, dk = r[mm][0], r[~mm][0]
            if (e == 0 or (lt != dk).any()) and (r == np.where(mm[:, :, None], lt, dk)).all():  # uniform: white
                return e, lt, dk
    out = [edge(f) for f in fr]
    w0 = next(t for t, o in enumerate(out) if o)
    assert w0 > 8 and all(out[w0:]) and all(a[0] >= b[0] for a, b in zip(out[w0:], out[w0 + 1:])), w0
    Image.fromarray(m).save(os.path.join(OUT, 'wipe.png'))
    json.dump([[e, [int(v) for v in lt], [int(v) for v in dk]] for e, lt, dk in out[w0:]],
              open(os.path.join(OUT, 'wipe.json'), 'w'))


def cards():
    """The ARCADE and ENDURANCE course cards cardAK / cardEK.png (K = location): their distance is the
    mode's own course (ARCADE Arkansas 15 KM, ENDURANCE 16, TIME TRIAL and CHAMPIONSHIP 18: modes()'
    cardK). Card scenes: ARCADE 7 + 3j, ENDURANCE $60 + 2j (j = the mode's course order), run from
    the race state (C1A0 = scene - 1, PC = 3DB8: the scene switch); the TIME TRIAL scenes so give
    modes()' cards exactly, settled from frame ~70."""
    import io
    from pyboy import PyBoy
    import gbtracks
    st = open(gbrace.state_path(0), 'rb').read()
    for tag, order, s0, ds in (('A', gbtracks.ARCADE, 7, 3), ('E', gbtracks.ENDURE, 0x60, 2)):
        for j, k in enumerate(order):
            p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
            p.set_emulation_speed(0)
            p.load_state(io.BytesIO(st))
            p.memory[0xC1A0] = s0 + ds * j - 1
            p.register_file.PC = 0x3DB8
            p.tick(149, False)
            p.tick(1, True)
            a = p.screen.image.convert('RGB')
            p.tick(1, True)
            assert a.tobytes() == p.screen.image.convert('RGB').tobytes(), 'card %s%d not settled' % (tag, k)
            a.save(os.path.join(OUT, 'card%s%d.png' % (tag, k)))
            p.stop(False)


def tover():
    """GB "TIME OVER RETRY ?" (ARCADE: the first course raced without a button, TIME runs out) and
    "RETRY ?" (ENDURANCE: its first course, the player eliminated by a poke, C52D = $fe, at 6000)
    signs per language, and their fall (the OPTIONS sign falls the same way from the title: optL.png). From the tune (bank $21 song 1, 0:0078 B = 1): a gradient (the
    window, colours per line), Dastardly's car (sprites) drives in from the right, the sign (BG) falls
    (its bottom on line wy, 0 -> 144) and crushes it. Each sign: a run with the sprites off ->
    toverL / retryL.png (landed, no car); retry 0 also with them -> fall_bg.png (the gradient),
    fall_carK.png (car images: x from its leftmost sprite, rows from y0) and fall.json (frames from the
    gradient's first to the last change: wy, car image (-1: none), car x; y0 per car). Asserted on
    every frame of every run: gradient, then on lines y < wy the sign's line 144 - wy + y where it is
    not gradient (its gradient columns take the screen line's colours), then the car over all."""
    import json
    import numpy as np

    def rec(L, kind, objoff, pre=8):
        sel, poke = {'tover': ([(TITLE_A, 'a'), (RACER_A, 'a'), (4450, 'a')], None),
                     'retry': ([(3900, 'down'), (4200, 'a'), (4450, 'a'), (4700, 'a'), (4950, 'a')], 6000),
                     'opt': ([(3900 + 60 * i, 'down') for i in range(4)] + [(4200, 'a')], None)}[kind]
        t1 = 4100 if kind == 'opt' else 4600  # (OPTIONS: the same fall from the title's A)
        ev = dict([(3300 + 40 * i, 'down') for i in range(L)] + [(LANG, 'a')] + sel)
        p = gbrace.boot()
        st = {'n': 0, 's1': None}

        def song(_):
            if p.register_file.B == 1 and st['n'] > t1 and st['s1'] is None:
                st['s1'] = st['n']
        p.hook_register(0, 0x78, song, None)
        fr, oam = [], []
        for n in range(1, 20000):
            st['n'] = n
            if n in ev:
                p.button_press(ev[n])
            if n - 8 in ev:
                p.button_release(ev[n - 8])
            if n == poke:
                p.memory[0xc52d] = 0xfe
            if objoff and n > t1:
                p.memory[0xff40] &= ~2
            on = n > t1
            p.tick(1, on)
            if on:
                fr.append(np.array(p.screen.image.convert('RGB')))
                oam.append(bytes(p.memory[a] for a in range(0xfe00, 0xfea0)))
                if st['s1'] is None:  # the pre frames before the tune kept
                    del fr[:-pre], oam[:-pre]
                elif len(fr) == FALLN - 8 + pre:
                    break
        p.stop(save=False)
        assert len(fr) == FALLN - 8 + pre, (kind, L)
        return fr, oam

    def model(g, s, w):
        out = g.copy()
        if w:
            sl = s[144 - w:]
            out[:w] = np.where((sl != g[144 - w:]).any(2)[:, :, None], sl, g[:w])
        return out

    def layout(o):  # the car's sprites: leftmost x, their arrangement
        sp = [(o[k + 1] - 8, o[k] - 16, o[k + 2], o[k + 3]) for k in range(0, 160, 4) if 0 < o[k] < 160 and o[k + 1]]
        if sp:
            x0 = min(s[0] for s in sp)
            return x0, tuple(sorted((s[0] - x0,) + s[1:] for s in sp))

    A, oam = rec(0, 'retry', False, WIPEPRE)
    B = rec(0, 'retry', True, WIPEPRE)[0]
    g = B[-FALLN + 40]
    t0 = next(t for t in range(len(B)) if (B[t] == g).all())
    assert t0, 'the gradient before the recording'
    tend = max(t for t in range(1, len(A)) if (A[t] != A[t - 1]).any() or (B[t] != B[t - 1]).any())
    assert tend < len(A) - 20, tend
    wipe(A[:t0])
    s = B[-1]
    wys, w = [], 0
    for t in range(t0, tend + 1):
        while not (model(g, s, w) == B[t]).all():
            w += 1
            assert w <= 144, t
        wys.append(w)
    lays, cars, tl = [], [], []
    for j, t in enumerate(range(t0, tend + 1)):
        lt = layout(oam[t - 1])  # the screen shows the previous frame's OAM
        if lt is None:
            tl.append((wys[j], -1, 0))
            continue
        if lt[1] not in lays:
            lays.append(lt[1])
            cars.append((np.zeros((144, 256, 3), np.uint8), np.zeros((144, 256), bool)))
        k = lays.index(lt[1])
        tl.append((wys[j], k, lt[0]))
        ys, xs = np.nonzero((A[t] != B[t]).any(2))
        c, m = cars[k]
        c[ys, xs - lt[0]] = A[t][ys, xs]
        m[ys, xs - lt[0]] = True
    for j, t in enumerate(range(t0, tend + 1)):
        w, k, x0 = tl[j]
        out = model(g, s, w)
        if k >= 0:
            c, m = cars[k]
            ys, dxs = np.nonzero(m)
            v = x0 + dxs < 160
            out[ys[v], x0 + dxs[v]] = c[ys[v], dxs[v]]
        assert (out == A[t]).all(), t  # the car over the sign
    y0s = []
    for k, (c, m) in enumerate(cars):
        ys, dxs = np.nonzero(m)
        y0s.append(int(ys.min()))
        im = np.zeros((ys.max() - ys.min() + 1, dxs.max() + 1, 4), np.uint8)
        im[ys - ys.min(), dxs, :3] = c[ys, dxs]
        im[ys - ys.min(), dxs, 3] = 255
        Image.fromarray(im, 'RGBA').save(os.path.join(OUT, 'fall_car%d.png' % k))
    Image.fromarray(g).save(os.path.join(OUT, 'fall_bg.png'))
    json.dump(dict(frames=[[int(v) for v in e] for e in tl], y0=y0s), open(os.path.join(OUT, 'fall.json'), 'w'))
    for kind in ('tover', 'retry', 'opt'):  # optL.png: the OPTIONS sign (30_menu.py fall, gbmenu options)
        for L in range(LANGS):
            b = B if (kind, L) == ('retry', 0) else rec(L, kind, True)[0]
            u = next(t for t in range(len(b)) if (b[t] == g).all())
            s = b[-1]
            for j in range(tend + 1 - t0):
                assert (model(g, s, wys[j]) == b[u + j]).all(), (kind, L, j)
            Image.fromarray(s).save(os.path.join(OUT, '%s%d.png' % (kind, L)))


def main():
    os.makedirs(OUT, exist_ok=True)
    tover()
    languages()
    racer_scene()
    modes()
    password()
    boot_clips()
    intro()
    title_layers()
    # title cursor: ARCADE .. OPTIONS (Down)
    run([(LANG, 'a')] + [(3900 + 60 * i, 'down') for i in range(4)],
        {3890: 'title0', **{3900 + 60 * i + 50: 'title%d' % (i + 1) for i in range(4)}})
    # racer select: racer 0, then Right x6
    run([(LANG, 'a'), (TITLE_A, 'a')] + [(4250 + 100 * j, 'right') for j in range(6)],
        {4240: 'racer0', **{4250 + 100 * j + 90: 'racer%d' % (j + 1) for j in range(6)}})
    # challenge select: FUN, SUPER, CRAZY (locked)
    run([(LANG, 'a'), (TITLE_A, 'a'), (RACER_A, 'a'), (4400, 'right'), (4560, 'right')],
        {4390: 'chal0', 4550: 'chal1', 4710: 'chal2'})
    cards()
    tt_signs()  # the challenge / TIME TRIAL signs (30_menu.py signsel; signs() reads sign_ttK)
    signs()
    tt_digits()  # sign_ttd8.png last (build.py)


if __name__ == '__main__':
    password() if sys.argv[1:] == ['password'] else main()
