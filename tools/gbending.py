"""GB screens after a won cup (PyBoy) for the Jaguar (patches/30_menu.py ending()).
GB (02:72ed, 02:737b, 06:4000): when the CRAZY CUP is announced or CRAZY unlocks a racer, CAEF = the
racers unlocked as a code 0-15 (CAD5 bits 0 / 6 / 2 / 4 = Dastardly / Perfect / Red Max / Army
Surplus); CRAZY won sets CAEF $fe first. After the podium, scene 6 (0:0666, the challenge select)
reads CAEF: a code -> scene $7f + code = the PASSWORD screen (Muttley and a sign; a button ends it),
CAEF then $fe (code != 0) or $ff; $fe -> scene $78 = the player's ending (scenery scrolling, its car,
its text scrolling: per racer and language), $79 / $7a credits (from white, 26 pages of 256 frames),
$7b THE END (the Mean Machine), then the title. Captured by forcing C1A0 = 5 (scene 6 next), CAEF and
C1C3 (GB racer id) when the language screen ends.
gbending.py -> build/gbending/: pwK.png (code K), end_bandN.png + end_textL_G.png + end_carG_K.png
(RGBA) + endt_*.png (THE END) + cred_fade.png (frames stacked) + credK.png, ending.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbrace, gbsprites
from PIL import Image

OUT = os.path.join(gbrace.BUILD, 'gbending')
LANG_A = 3730  # language screen: A (gbmenus.py LANG); Down x L before it
W, H = 160, 144
LANGS = 6
GIDS = range(8)  # GB racer ids (Jaguar racer r = (1 - g) & 7)


def state(L):
    """PyBoy just before the language screen's A, language L selected (state cached)."""
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'lang%d.state' % L)
    if not os.path.exists(path):
        p = gbrace.boot()
        downs = [3600 + 30 * i for i in range(L)]
        for n in range(1, LANG_A - 4):
            if n in downs:
                p.button_press('down')
            if n - 8 in downs:
                p.button_release('down')
            p.tick(1, False)
        with open(path, 'wb') as f:
            p.save_state(f)
        p.stop(save=False)
    p = gbrace.boot()
    with open(path, 'rb') as f:
        p.load_state(f)
    return p


def run(L, code, g, stop, nospr=False, mask=False, keys=()):
    """Language L, CAEF = code, C1C3 = g -> per frame dict(sc = scene (C1A0), img = RGB bytes,
    mask = set of sprite pixels shown (OAM at the end of the previous frame), if mask) until
    stop(scene, frame index) is true. keys: [(frame index, button)] pressed 8 frames."""
    p = state(L)
    st = [0]

    def hook(ctx):
        if st[0] == 0 and p.memory[0xC1A0] == 3:
            p.memory[0xC1A0], p.memory[0xCAEF], p.memory[0xC1C3] = 5, code, g
            st[0] = 1
    p.hook_register(0, 0x3db8, hook, None)
    ev = [(4, 'a')] + [(i + 10000, b) for i, b in keys]
    rec, n, prev = [], 0, set()
    while True:
        n += 1
        k = len(rec) + 10000 if st[0] else -1
        for t, b in ev:
            if n == t or k == t:
                p.button_press(b)
            if n == t + 8 or k == t + 8:
                p.button_release(b)
        if nospr:
            p.memory[0xFF40] = p.memory[0xFF40] & ~2
        p.tick(1, st[0] == 1)
        if st[0]:
            r = dict(sc=p.memory[0xC1A0], img=p.screen.image.convert('RGB').tobytes())
            if mask:
                r['mask'] = prev
                im = gbsprites.render(p)[0].tobytes()
                prev = {i // 3 for i in range(0, len(im), 3) if im[i:i + 3] != bytes(gbsprites.MAGENTA)}
            rec.append(r)
            if stop(r['sc'], len(rec) - 1):
                break
    p.stop(save=False)
    return rec


def px(img, x, y):
    i = 3 * (W * y + x)
    return img[i:i + 3]


def motion(frames, y):
    """Row y of each frame: content shift from the previous frame (cur[x] = prev[x - d]), None when the
    row is uniform (any shift fits); 'x' when no shift in -2..2 fits."""
    out = [0]
    for a, b in zip(frames, frames[1:]):
        ra, rb = a[3 * W * y:3 * W * (y + 1)], b[3 * W * y:3 * W * (y + 1)]
        if len(set(ra[i:i + 3] for i in range(0, len(ra), 3))) == 1 == len(set(rb[i:i + 3] for i in range(0, len(rb), 3))) and ra == rb:
            out.append(None)
            continue
        fit = [d for d in (0, -1, 1, -2, 2) if all(rb[3 * x:3 * x + 3] == ra[3 * (x - d):3 * (x - d) + 3]
                                                   for x in range(2, W - 2))]
        out.append(fit[0] if len(fit) == 1 else None if fit else 'x')  # several fit: ambiguous
    return out


def analyse(name, frames):
    """Print the rows' motion classes (development aid)."""
    last = None
    for y in range(H):
        m = motion(frames, y)
        key = (m.count(0), m.count(-1), m.count(1), m.count(None), m.count('x'))
        if key != last:
            print(name, 'row', y, 'still %d  -1: %d  +1: %d  uniform %d  other %d' % key)
            last = key


E_BANDS = [(26, 104), (104, 128), (132, 140)]  # ending: hills (1 px / 2 frames), ground, text (measured: analyse)
T_BANDS = [(26, 104), (104, 144)]  # THE END: hills, ground (they stop before the end)
PAD = 168  # strip columns past the last start (gbmenu.s band shows 21 phrases)


def white(img):
    return img == b'\xff' * len(img)


def offsets(frames, rows):
    """Band rows (y0, y1): per frame the shift of its content from the first frame (sum of motion())."""
    ms = [motion(frames, y) for y in range(*rows)]
    o, out = 0, []
    for f in range(len(frames)):
        ds = {m[f] for m in ms} - {None}
        assert len(ds) <= 1 and 'x' not in ds, (rows, f, ds)
        o += ds.pop() if ds else 0
        out.append(o)
    return out


def strip(frames, rows, off, period, masks=None, xs=(0, W)):
    """Rebuild a band as a strip: screen x of frame f shows strip column x - off[f] (+ base so that
    columns start at 0). period: columns wrap (the GB BG is 256 px wide), the strip = period + PAD
    columns; else the whole travel + PAD. Every pixel must agree (asserted). -> (RGB image, base)."""
    y0, y1 = rows
    col = {}
    for f, img in enumerate(frames):
        for y in range(y0, y1):
            for x in range(*xs):
                if masks and (W * y + x) in masks[f]:
                    continue
                s = x - off[f]
                if period:
                    s %= period
                c = px(img, x, y)
                assert col.setdefault((s, y), c) == c, (rows, f, x, y)
    ss = sorted({s for s, y in col})
    base = 0 if period else max(0, -ss[0])  # column 0 = content column 0 (unseen columns: black)
    width = (period or ss[-1] + 1 + base) + PAD
    width += -width % 8
    im = Image.new('RGB', (width, y1 - y0))
    for s in range(width):
        for y in range(y0, y1):
            k = (s % period if period else s - base, y)
            assert k in col or not period, (rows, k)  # a wrapping band: every column seen
            im.putpixel((s, y - y0), tuple(col.get(k, b'\0\0\0')))
    return im, base


def sprites(recs, name, y1=H):
    """Sprite pixels of each frame (mask, rows < y1) -> one RGBA image per distinct content (its box's
    x 8-aligned): name_K.png; returns per frame (image index (-1 = none), x, y)."""
    keys, seq = [], []
    for r in recs:
        m = [q for q in r['mask'] if q // W < y1]
        if not m:
            seq.append((-1, 0, 0))
            continue
        xs, ys = [q % W for q in m], [q // W for q in m]
        x0, ya = min(xs) & ~7, min(ys)
        w, h = -(-(max(xs) + 1 - x0) // 8) * 8, max(ys) + 1 - ya
        data = {(q % W - x0, q // W - ya): px(r['img'], q % W, q // W) for q in m}
        key = (w, h, tuple(sorted(data.items())))
        if key not in keys:
            keys.append(key)
        seq.append((keys.index(key), x0, ya))
    for k, (w, h, data) in enumerate(keys):
        im = Image.new('RGBA', (w, h))
        for (x, y), c in data:
            im.putpixel((x, y), tuple(c) + (255,))
        im.save(os.path.join(OUT, '%s_%d.png' % (name, k)))
    return seq


def scene(recs, sc):
    """The frames of scene sc that are not white (its fade / cut from white)."""
    fr = [r for r in recs if r['sc'] == sc]
    return [r for r in fr if not white(r['img'])]


def cached(name, f):
    """f() saved as build/gbending/NAME.pkl (delete to capture again)."""
    import pickle
    path = os.path.join(OUT, name + '.pkl')
    if not os.path.exists(path):
        pickle.dump(f(), open(path, 'wb'))
    return pickle.load(open(path, 'rb'))


def capture():
    """-> build/gbending (see the module doc)."""
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    for L in range(LANGS):
        state(L).stop(save=False)
    info = dict()
    # PASSWORD screens (language-independent: checked in French)
    for code in range(16):
        if os.path.exists(os.path.join(OUT, 'pw%d.png' % code)):
            continue
        r = run(0, code, 1, lambda sc, i: i > 60)
        Image.frombytes('RGB', (W, H), r[-1]['img']).save(os.path.join(OUT, 'pw%d.png' % code))
        assert r[-1]['sc'] == 0x7f + code
    # racer 1 (Slag), English, sprites off: the bands of the ending and of THE END
    B, A = cached('B', lambda: run(0, 0xfe, 1, lambda sc, i: sc == 4, nospr=True)), \
        cached('A', lambda: run(0, 0xfe, 1, lambda sc, i: sc == 4, mask=True))
    eb = [r['img'] for r in scene(B, 0x78)]
    tb = [r['img'] for r in scene(B, 0x7b)]
    info['end_off'], info['end_base'] = [], []
    for k, rows in enumerate(E_BANDS[:2]):
        off = offsets(eb, rows)
        im, base = strip(eb, rows, off, 256)
        im.save(os.path.join(OUT, 'end_band%d.png' % k))
        info['end_off'].append(off)
    Image.frombytes('RGB', (W, H), eb[0]).save(os.path.join(OUT, 'end_bg.png'))
    info['endt_off'] = []
    for k, rows in enumerate(T_BANDS):
        off = offsets(tb, rows)
        im, base = strip(tb, rows, off, 256)
        im.save(os.path.join(OUT, 'endt_band%d.png' % k))
        info['endt_off'].append(off)
    Image.frombytes('RGB', (W, H), tb[0]).save(os.path.join(OUT, 'endt_bg.png'))
    # THE END sprites (car, its words, the crash)
    ta = scene(A, 0x7b)
    assert len(ta) == len(tb)
    info['endt_seq'] = sprites(ta, 'endt_spr')
    # credits: from white to the first page = a clip (colours only); then the pages
    cr = [r['img'] for r in A if r['sc'] in (0x79, 0x7a)]
    ch = [f for f in range(1, len(cr)) if cr[f] != cr[f - 1]]
    fade_end = next(f for f in ch if f > ch[0] + 70)  # first page (after the fade's steps)
    clip = Image.new('RGB', (W, H * fade_end))
    for f in range(fade_end):
        clip.paste(Image.frombytes('RGB', (W, H), cr[f]), (0, H * f))
    clip.save(os.path.join(OUT, 'cred_fade.png'))
    pages = [f for f in ch if f >= fade_end and f - 1 not in ch and f < len(cr) - 1]  # (the last: the cut)
    for k, f in enumerate(pages):
        Image.frombytes('RGB', (W, H), cr[f + 4]).save(os.path.join(OUT, 'cred%d.png' % k))
    info['cred'] = dict(fade=fade_end, pages=[f - fade_end for f in pages], end=len(cr) - fade_end)
    # ending per racer and language: its text strip, its length; per racer (English) its car
    jobs = [(L, g) for g in GIDS for L in range(LANGS)]
    with Pool(6) as pool:
        res = pool.map(ending_one, jobs)
    info['text'] = {}
    for (L, g), (n, base, off, seq) in zip(jobs, res):
        info['text']['%d_%d' % (L, g)] = (n, base, off)
        if L == 0:
            info.setdefault('car', {})[str(g)] = seq
    json.dump(info, open(os.path.join(OUT, 'ending.json'), 'w'))


def ending_one(job):
    """Language L, GB racer g: its ending's text strip (end_textL_G.png) -> (frames, strip base, text
    offsets, and in English its car: per frame (image, x, y))."""
    L, g = job
    rec = run(L, 0xfe, g, lambda sc, i: sc == 0x79, mask=L == 0)
    fr = scene(rec, 0x78)
    imgs = [r['img'] for r in fr]
    rows = E_BANDS[2]
    off = offsets(imgs, rows)
    im, base = strip(imgs, rows, off, None, xs=(8, W - 8))  # (the GB writes the text's tiles at the edges)
    im.save(os.path.join(OUT, 'end_text%d_%d.png' % (L, g)))
    seq = sprites(fr, 'end_car%d' % g, E_BANDS[2][0]) if L == 0 else None
    return len(fr), base, off, seq


if __name__ == '__main__':
    if sys.argv[1:] == []:
        capture()
    if sys.argv[1:] == ['analyse']:
        B = run(0, 0xfe, 1, lambda sc, i: sc == 4, nospr=True)
        e = [r['img'] for r in B if r['sc'] == 0x78][8:]
        t = [r['img'] for r in B if r['sc'] == 0x7b]
        analyse('end', e)
        analyse('theend', t)
