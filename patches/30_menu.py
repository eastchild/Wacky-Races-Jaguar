"""GB menus instead of Super Burnout's (src/gbmenu.s; v1: English, ARCADE only).
The title module ($994e08) initialises as usual; its menu loop ($846e) jumps to gbmenu (cart),
which shows GB screens captured by tools/gbmenus.py (build/gbmenu/*.png) with its own OP list and
VBlank ISR, then leaves through the module's start-race path ($a3a4: music, return to the boot
loop). After a race the module used to resume inside its menus ($830e bne $8608, $209e set): now
it always restarts, so it comes back to gbmenu.
Title screen (user: the road animated with Super Burnout's rendering): background = the GB title
without sprites, ground bands per line (x=0 colour) under the road; the road = one 16 bpp scaled
bitmap per Jaguar line (as Burnout's road: a row of the GB road texture of slot 0, 20_tracks
roadtex(), scaled to the GB road width, row by distance + a scroll); the GB sprites (logo, menu)
= an 8 bpp transparent overlay per cursor position whose animated colours (the selected item's
32-frame cycle) are CLUT entries rewritten every VBlank."""
import json, os, struct
from PIL import Image
import sbunpack, gbrace

MENU = 0x994e08
BOOTMOD = 0x994784  # first module: Burnout copyright text (fades) + loads the sound samples
CLIPS = [('infogrames', 114), ('warner', None)]  # GB boot logos; Infogrames: lines >= 114 ("LICENSED BY
# Nintendo") blanked, as the user had it removed from the recompiled port
# Screen ids: 0 title background; the course cards (slot order: TIME TRIAL / CHAMPIONSHIP, ARCADE,
# ENDURANCE: each mode's distance, tools/gbmenus.py cards()); the language sign (cursor 0-5); the
# OPTIONS sign per language (cursor on EXIT; cursor and values are patches); the racer select
# background per language (racers: animated objects); the sign selects (signsel); the TIME OVER /
# RETRY gradient (fall: the signs and the car are objects); last the intro sky.
# (The GB challenge / TIME TRIAL course screens are gone: the sign selects replaced them.)
LANGS = 6
SHOTS = ['card%s%d' % (m, k) for m in ('', 'A', 'E') for k in range(9)] + ['lang%d' % L for L in range(LANGS)]
T_CARD = 1
T_LANG = T_CARD + 27
T_OPT = T_LANG + LANGS
T_RS = T_OPT + LANGS
RSB = 0x100000  # racer select RAM: scenery + road strips, then the current text, then cars/portraits
RSTEXT, RSCARS = 0x10a000, 0x112000  # (German Red Max text: 29.5 KB)
RSSLOT = 0xf000  # 2 slots of racer images from RSCARS (to the screen buffers $130670)
LOCKED = [1, 3, 5, 7]  # = tools/gbmenus.py: racers locked at first (silhouette sets 8 + i; gbmenu.s LKI)
# OPTIONS PASSWORD (GB 01:724d): each sets the GB lock mask $CAD5 (bit (1 - r) & 7 = racer r unlocked)
# and both cups won (CB03 / CB04), then the title; MUTTLEY also sets CAF0 (Select ends a race: not ported)
PASSWORDS = [('BLDFMTZ', 0xaa), ('TDHZGBB', 0xab), ('MCDFGHJ', 0xea), ('JDMRRPG', 0xeb), ('CCBLLHT', 0xae),
             ('NMGVZZJ', 0xaf), ('TBBPLZX', 0xee), ('KBDTPPM', 0xef), ('CHKZMNP', 0xba), ('RBRZWNP', 0xbb),
             ('CQLSPHJ', 0xfa), ('BCHJHLP', 0xfb), ('VCDPVZB', 0xbe), ('DKXZKHJ', 0xbf), ('LLKBPMK', 0xfe),
             ('VWDFZDK', 0xff), ('MUTTLEY', 0xff)]
NRS = 8 + len(LOCKED)  # racer select image/text sets
RSENT = 10  # RSIMG entries per racer: the portrait + up to 9 car images (Army Surplus has 9)
FIRST = [0, 7, 6]  # challenge -> its first course slot (FUN: Arkansas, SUPER: Nevada, CRAZY: Oregon;
# CRAZY is locked until FUN and SUPER are won: gbmenu CUPS bit 2)
# each challenge's 3 courses in order (slots): FUN Arkansas Missouri Mississippi, SUPER Nevada Alaska
# New York, CRAZY Oregon Michigan Hawaii (ARCADE races them in a row)
CHSLOTS = [0, 3, 8, 7, 2, 4, 6, 5, 1]
assert all(f in (-1, CHSLOTS[3 * c]) for c, f in enumerate(FIRST))
# gbmenu MODE (0 ARCADE 1 ENDURANCE 2 CHAMPIONSHIP 3 TIME TRIAL) x 9 + course slot -> its card's screen
# (CHAMPIONSHIP's courses are TIME TRIAL's roads: the same distances, the same cards)
CARDS = [T_CARD + 9 * c + k for c in (1, 2, 0, 0) for k in range(9)]
# ENDURANCE / CHAMPIONSHIP: their 1st course (then gbmenu endur / champ)
MODESLOT = [0, 8, 6, 0]
ENDSLOTS = [8, 0, 6, 3, 7, 5, 2, 4, 1]  # ENDURANCE's 9 courses in order (= tools/gbtracks.py ENDURE)
CHAMPSLOTS = [6, 1, 2, 3, 4, 5, 0, 7, 8]  # CHAMPIONSHIP's (= tools/gbtracks.py CHAMP)
assert MODESLOT[1] == ENDSLOTS[0] and MODESLOT[2] == CHAMPSLOTS[0]
PATCH = 0x13c000  # RAM of the TIME TRIAL / OPTIONS patches (the title overlay's area)
LIST = 0x144000  # = gbmenu.s LIST: slot 0 background, road objects, overlay, STOP (32 bytes each)
# Full screen as the race (352 x 240): 160 x 144 scaled x2.19 / x1.66 (3.5 fixed point), sharp pixels
HS, VS = 0x46, 0x35
XS, YS = HS / 32, VS / 32
XPOS, LINE0 = 1, 12  # 350 px from x 1; first visible Jaguar line (YPOS = 2 + 2 * line, half lines)
YPOS = 2 + 2 * LINE0
G0, GV = 94, 135  # GB title: first road/ground line, last line whose x=0 pixel is ground
SPEED = 0x100  # road scroll per frame, in texture entries x 256 (tuned on screen)
GLOOP, NG = 40, 144 - G0  # GB title ground bands: colour cycle (frames), lines
SIGN0, SIGN2, SPRS = 0x13c000, 0x130670, 0x147000  # intro images in RAM (SIGN1 follows SIGN0, by size)
OVB = 0x100000  # intro sprite layer: 2 composed 160x144 buffers ($100000, $106000; unused by the title)
# (SIGN2 = screen buffer FB0: free during the intro, whose sky is the first screen shown, in FB1)


def rgb16(c):
    return (c[0] >> 3) << 11 | (c[2] >> 3) << 6 | (c[1] >> 3) << 1 | 1


def screen(im, cols=None):
    """-> 512-byte palette (RGB, VARMOD bit 0 = 1; index 0 unused: transparent for overlays) + 160x144
    8 bpp pixels. cols: palette order to use (default: the image's colours)."""
    cols = cols or sorted(set(im.getdata()))
    assert len(cols) <= 255
    pal = [0] + [rgb16(c) if isinstance(c, tuple) else 0 for c in cols]
    pal += [0] * (256 - len(pal))
    idx = {c: i + 1 for i, c in enumerate(cols)}
    return struct.pack('>256H', *pal) + bytes(idx[c] for c in im.getdata())


def title(d):
    """-> (background screen, [overlay blob per cursor position], ground table, its first CLUT index).
    Overlay blob: 160x144 pixels (0 = transparent), word n, n x (word CLUT index, 32 RGB words: colour
    per frame). Ground (under the road): GB lines G0-143 have their own CLUT entry each; the table
    = GLOOP frames x NG colours (the GB band colours at x=0, line GV's below it)."""
    ld = lambda s, t, k: Image.open(os.path.join(d, 'title%d_%s%d.png' % (s, t, k))).convert('RGB')
    bg = ld(0, 'b', 0)
    gtab = [rgb16(ld(0, 'b', k).getpixel((0, min(y, GV)))) for k in range(GLOOP) for y in range(G0, 144)]
    cols = sorted(set(bg.crop((0, 0, 160, G0)).getdata()))
    layers = []
    for s in range(5):
        a = [list(ld(s, 'a', k).getdata()) for k in range(32)]
        b = [list(ld(s, 'b', k).getdata()) for k in range(32)]
        seq = [tuple(a[k][i] for k in range(32)) if any(a[k][i] != b[k][i] for k in range(32)) else None
               for i in range(160 * 144)]
        layers.append(seq)
        cols += sorted({q[0] for q in seq if q and len(set(q)) == 1} - set(cols))
    anim0 = len(cols)  # animated colours: own CLUT entries from here (the same ones for every overlay)
    out = []
    nanim = 0
    for seq in layers:
        anims = sorted({q for q in seq if q and len(set(q)) > 1})
        nanim = max(nanim, len(anims))
        px = bytes(0 if q is None else cols.index(q[0]) + 1 if len(set(q)) == 1 else anim0 + 1 + anims.index(q)
                   for q in seq)
        out.append(px + struct.pack('>H', len(anims)) +
                   b''.join(struct.pack('>H32H', anim0 + 1 + i, *[rgb16(c) for c in q]) for i, q in enumerate(anims)))
    g0 = anim0 + nanim + 1  # first ground CLUT index
    assert g0 + NG - 1 <= 255, g0 + NG - 1
    cols += [None] * nanim
    for y in range(G0, 144):  # placeholders, replaced by the ground indexes below
        for x in range(160):
            bg.putpixel((x, y), cols[0])
    scr = bytearray(screen(bg, cols))
    scr[2 * g0:2 * (g0 + NG)] = struct.pack('>%dH' % NG, *gtab[:NG])
    scr[512 + 160 * G0:] = bytes(g0 + y - G0 for y in range(G0, 144) for x in range(160))
    return bytes(scr), out, struct.pack('>%dH' % len(gtab), *gtab), g0


def clip(path, blank):
    """GB frames whose changes are colours only (logos with fades) -> (packed index image, palette
    table: per frame the colours of classes 1..n (RGB words), frames, n). A class = the colour
    sequence of a pixel. blank: lines from there take the colour of pixel (0, 0)."""
    im = Image.open(path).convert('RGB')
    nf = im.height // 144
    fr = [list(im.crop((0, 144 * i, 160, 144 * (i + 1))).getdata()) for i in range(nf)]
    seq = [tuple(f[0 if blank and i >= 160 * blank else i] for f in fr) for i in range(160 * 144)]
    cls = sorted(set(seq))
    assert len(cls) <= 255, (path, len(cls))
    idx = {c: i + 1 for i, c in enumerate(cls)}
    pal = struct.pack('>%dH' % (nf * len(cls)), *(rgb16(c[k]) for k in range(nf) for c in cls))
    return sbunpack.pack(bytes(idx[q] for q in seq)), pal, nf, len(cls)


def intro(d):
    """GB intro credits (tools/gbmenus.py intro.json) -> (sky screen, packed images, image table, frame
    records, sprite records, frames, SIGN1). Images (8 bpp, 0 = transparent) in RAM: the three signs
    at SIGN0 / SIGN1 (right after SIGN0) / SIGN2, the 8x16 sprite tiles from SPRS. Image table: 16
    bytes per image (address, bytes per row, rows, phrase 2 without XPOS). Frame record (the sign,
    an OP object): word n, n x (word image, word rows skipped (top clip), word rows shown, word XPOS,
    word YPOS). Sprite record (user: one scaled object per sprite showed seams): word n, n x (word
    tile, word GB x, word GB y) in drawing order (highest OAM priority last), composed by gbmenu.s
    into one 160x144 layer scaled as the screen."""
    import json
    j = json.load(open(os.path.join(d, 'intro.json')))
    sky = Image.new('RGB', (160, 144))
    for y, c in enumerate(j['sky']):
        for x in range(160):
            sky.putpixel((x, y), tuple(c))
    imgs = [Image.open(os.path.join(d, 'intro_sign%d.png' % k)).convert('RGBA') for k in (0, 1, 2)] + \
           [Image.open(os.path.join(d, 'intro_spr%d.png' % k)).convert('RGBA') for k in range(j['nspr'])]
    cols = sorted(set(sky.getdata()) | {c[:3] for im in imgs for c in im.getdata() if c[3]})
    assert len(cols) <= 255, len(cols)
    ix = {c: i + 1 for i, c in enumerate(cols)}
    raw = [bytes(ix[c[:3]] if c[3] else 0 for c in im.getdata()) for im in imgs]
    sign1 = (SIGN0 + len(raw[0]) + 7) & ~7  # (a fixed SIGN1 once overlapped a taller SIGN0)
    addr = [SIGN0, sign1, SIGN2] + [SPRS + 128 * k for k in range(j['nspr'])]
    assert sign1 + len(raw[1]) <= LIST and len(raw[2]) <= 23552 and SPRS + 128 * j['nspr'] <= 0x14b670
    tab = b''
    for im, a in zip(imgs, addr):
        dw = im.width // 8
        p2 = 3 << 12 | 1 << 15 | dw << 18 | dw << 28 | 1 << 47  # 8 bpp, TRANS
        tab += struct.pack('>IHHII', a, im.width, im.height, p2 >> 32, p2 & 0xffffffff)
    recs, srecs = b'', b''
    for f in j['frames']:
        objs = [tuple(f['sign'])] if f['sign'] else []
        spr = [(k, x, y) for k, x, y in f['spr'] if -8 < x < 160 and -16 < y < 144]
        srecs += struct.pack('>H', len(spr)) + b''.join(struct.pack('>Hhh', *q) for q in spr)
        out = []
        for k, gx, gy, wy in objs:  # wy: the GB window (sky) hides the sign from that line down
            skip = max(0, -7 - gy)  # YPOS must stay >= 0: rows above GB line -7 are cut
            n = min(imgs[k].height, wy - gy) - skip
            if n <= 0 or gx >= 160 or gy >= 144 or gx + imgs[k].width <= 0:
                continue
            out.append(struct.pack('>HHHHH', k, skip, n, round(XPOS + gx * XS) & 0xfff,
                                   round(2 + 2 * (LINE0 + (gy + skip) * YS))))
        recs += struct.pack('>H', len(out)) + b''.join(out)
    sprites = b''.join(raw[3:])
    return screen(sky, cols), [sbunpack.pack(raw[0]), sbunpack.pack(raw[1]), sbunpack.pack(raw[2]), sbunpack.pack(sprites)], \
        tab, recs, srecs, len(j['frames']), sign1


def modes(d, img0):
    """OPTIONS (tools/gbmenus.py modes()) -> (screens, image table rows, per-language packed patch
    blob, OPTREC). Patches = opaque rectangles (8-px aligned) cut
    from the captures where they differ: per language the 3 DIFFICULTY values (GB
    order PRO KAMIKAZE BABY), the 2 SPEED values (KMH MPH) and the cursor car of the 4 rows
    (DIFFICULTY SPEED PASSWORD EXIT) selected / grey (per language: the boxes hold some text). All unpacked at PATCH (fixed slots: the
    image table rows of language L give that language's sizes). Images are numbered from img0. Record
    = (image, 0, rows, XPOS, YPOS) as gbmenu.s objs; OPTREC: per
    language 13 records: car selected rows 0-3, car grey rows 0-3, DIFFICULTY values 0-2, SPEED 0-1.
    Then the PASSWORD letters (gbmenus.py password(): 26 transparent 8x8 images, the same in every
    language, after its 13) -> syms: PWIMG (language 0's A), PWNP (images per language), PWXT (XPOS of
    the 7 cells), PWY, PWTAB (17 x 7 letters 0-25 + the racers unlocked, $2150), NPW."""
    ld = lambda n: Image.open(os.path.join(d, n + '.png')).convert('RGB')

    def bbox(a, b, rows=None):
        px = [(x, y) for y in (rows or range(144)) for x in range(160) if a.getpixel((x, y)) != b.getpixel((x, y))]
        x0, x1 = min(p[0] for p in px) // 8 * 8, -(-(max(p[0] for p in px) + 1) // 8) * 8
        return x0, min(p[1] for p in px), x1, max(p[1] for p in px) + 1

    def bands(a, b):  # difference blobs by rows
        ys = sorted({y for y in range(144) for x in range(160) if a.getpixel((x, y)) != b.getpixel((x, y))})
        out = [[ys[0], ys[0]]]
        for y in ys[1:]:
            if y > out[-1][1] + 1:
                out.append([y, y])
            out[-1][1] = y
        return [(a0, a1 + 1) for a0, a1 in out]
    scr = []
    opt = {(L, s): ld('opt%d_%s' % (L, s)) for L in range(LANGS) for s in ('exit', 'diff', 'kami', 'baby', 'speed', 'mph', 'pass')}
    glyph = Image.open(os.path.join(d, 'pwglyph.png')).convert('RGBA')
    glyphs = [glyph.crop((8 * k, 0, 8 * k + 8, 8)) for k in range(26)]
    ocols = sorted({c for im in opt.values() for c in im.getdata()} | {c[:3] for c in glyph.getdata() if c[3]})
    for L in range(LANGS):
        scr.append(screen(opt[L, 'exit'], ocols))
    per = []  # per language: [(image, box)] header, diff 0-2, speed 0-1, cursor cars selected rows 0-3, grey rows 0-3
    for L in range(LANGS):
        dv = [opt[L, 'diff'], opt[L, 'kami'], opt[L, 'baby']]
        db = [bbox(dv[0], dv[1]), bbox(dv[0], dv[2])]
        db = (min(db[0][0], db[1][0]), min(db[0][1], db[1][1]), max(db[0][2], db[1][2]), max(db[0][3], db[1][3]))
        sb = bbox(opt[L, 'speed'], opt[L, 'mph'])
        # cursor cars, cut from this language's captures (rows from the differences with its EXIT
        # capture): their 8-px aligned boxes take a bit of the row's text (French MOT DE PASSE starts
        # under the box; English cars cut it to "1OT DE PASSE")
        e = opt[L, 'exit']
        rowsel = {}
        for r, sh in enumerate(('diff', 'speed', 'pass')):
            bs = bands(e, opt[L, sh])
            rowsel[r] = bs[0]  # the cursor's new row (above EXIT)
            rowsel[3] = bs[-1]
        cx = bbox(e, opt[L, 'diff'], range(*rowsel[0]))
        cars = []
        for sel in (True, False):
            for r in range(4):
                src = (opt[L, ('diff', 'speed', 'pass', 'exit')[r]] if sel else (e if r < 3 else opt[L, 'diff']))
                box = (cx[0], rowsel[r][0], cx[2], rowsel[r][1])
                cars.append((src.crop(box), box))
        per.append([(im.crop(db), db) for im in dv] +
                   [(opt[L, sh].crop(sb), sb) for sh in ('speed', 'mph')] + cars + [(g, None) for g in glyphs])
    NP = len(per[0])  # 13 images per language + 26 letters
    # RAM slots: max size of each per-language patch
    slots, at = [], PATCH
    for i in range(NP):
        slots.append(at)
        at = (at + max(per[L][i][0].width * per[L][i][0].height for L in range(LANGS)) + 7) & ~7
    assert at <= 0x144000, hex(at)
    tab, blobs = b'', []

    def row(im, a):
        dw = im.width // 8
        p2 = 3 << 12 | 1 << 15 | dw << 18 | dw << 28 | (im.mode == 'RGBA') << 47  # 8 bpp, opaque (letters: TRANS)
        return struct.pack('>IHHII', a, im.width, im.height, p2 >> 32, p2 & 0xffffffff)

    def rec(k, im, box):
        return struct.pack('>HHHHH', k, 0, im.height, round(XPOS + box[0] * XS) & 0xfff, round(2 + 2 * (LINE0 + box[1] * YS)))
    for L in range(LANGS):
        tab += b''.join(row(im, slots[i]) for i, (im, box) in enumerate(per[L]))
    ix = lambda cols, im: bytes(cols.index(c[:3]) + 1 if len(c) < 4 or c[3] else 0 for c in im.getdata())
    for L in range(LANGS):
        blob = bytearray(at - PATCH)
        for i, (im, box) in enumerate(per[L]):
            data = ix(ocols, im)
            blob[slots[i] - PATCH:slots[i] - PATCH + len(data)] = data
        blobs.append(sbunpack.pack(bytes(blob)))
    optrec = b''.join(b''.join(rec(img0 + NP * L + 5 + i, *per[L][5 + i]) for i in range(8)) +
                      b''.join(rec(img0 + NP * L + i, *per[L][i]) for i in range(5)) for L in range(LANGS))
    unl = lambda v: sum(1 << r for r in range(8) if v >> ((1 - r) & 7) & 1)
    assert unl(0xaa) == sum(1 << r for r in range(8) if r not in LOCKED)
    gy = lambda y: round(2 + 2 * (LINE0 + y * YS))
    import gbmenus  # PW_X, PW_Y
    pw = dict(PWIMG=img0 + 13, PWNP=NP, PWY=gy(gbmenus.PW_Y), NPW=len(PASSWORDS),
              PWXT=cart(struct.pack('>7H', *(round(XPOS + (gbmenus.PW_X + 8 * c) * XS) & 0xfff for c in range(7)))),
              PWTAB=cart(b''.join(bytes(ord(ch) - 65 for ch in w) + bytes([unl(v)]) for w, v in PASSWORDS)))
    return scr, tab, blobs, optrec, pw


def racers(d):
    """Racer select (tools/gbmenus.py racer_scene) -> (background screens per language, strips blob,
    cars/portraits blob, RSIMG, RSSEQ, text blobs per language*NRS+set, text start offsets, XTAB).
    One palette for all (backgrounds, strips, texts, cars, portraits). RSIMG per racer: portrait +
    up to RSENT - 1 car frames, 12 bytes each (RAM address, width, height, GB x, YPOS; width 0 = unused). XTAB:
    XPOS of GB x = -256..319 (moving objects)."""
    import json
    j = json.load(open(os.path.join(d, 'rs.json')))
    ld = lambda n: Image.open(os.path.join(d, n + '.png'))
    bases = [ld('rs_base%d' % L).convert('RGB') for L in range(LANGS)]
    pano, road = ld('rs_pano').convert('RGB'), ld('rs_road').convert('RGB')
    texts = [[ld('rs_text%d_%d' % (L, r)).convert('RGB') for r in range(NRS)] for L in range(LANGS)]
    cars = [[ld('rs_car%d_%d' % (r, k)).convert('RGBA') for k in range(len(j['cars'][r]['pos']))] for r in range(NRS)]
    pors = [ld('rs_por%d' % r).convert('RGBA') for r in range(NRS)]
    cols = set()
    for im in bases + [pano, road] + [t for ts in texts for t in ts]:
        cols |= set(im.getdata())
    for im in [c for cs in cars for c in cs] + pors:
        cols |= {c[:3] for c in im.getdata() if c[3]}
    cols = sorted(cols)
    # 8 racers + silhouettes: 263 colours for one CLUT; merge the closest pairs (1 GB step apart)
    merge = {}
    while len(cols) > 255:
        dist, a, b = min((max(abs(p - q) for p, q in zip(a, b)), a, b) for n, a in enumerate(cols) for b in cols[n + 1:])
        assert dist <= 8, dist
        cols.remove(b)
        merge = {k: (a if v == b else v) for k, v in merge.items()}
        merge[b] = a
    if merge:
        fix = lambda im: (im.putdata([merge.get(c[:3], c[:3]) + c[3:] for c in im.getdata()]), im)[1]
        bases, pano, road = [fix(b) for b in bases], fix(pano), fix(road)
        texts = [[fix(t) for t in ts] for ts in texts]
        cars, pors = [[fix(c) for c in cs] for cs in cars], [fix(p) for p in pors]
    ix = {c: i + 1 for i, c in enumerate(cols)}
    raw = lambda im: bytes(ix[c[:3]] if (len(c) < 4 or c[3]) else 0 for c in im.getdata())
    scr = [screen(b, cols) for b in bases]
    strips = raw(pano) + raw(road)
    assert RSB + len(strips) <= RSTEXT
    # 2 RAM slots: racer r's set lives in slot r & 1 (silhouettes are odd racers'): the shown racer and
    # the one a transition brings in are neighbours, so never in the same slot; gbmenu unpacks a set
    # when its racer comes in (all 12 sets do not fit)
    robjs, rsimg = [], b''
    for r in range(NRS):
        blob, at = b'', RSCARS + RSSLOT * (r >= 8 or r & 1)
        dst = at
        ent = []
        for im, (gx, gy) in [(pors[r], j['pors'][r])] + list(zip(cars[r], j['cars'][r]['pos'])):
            ent.append(struct.pack('>IHHhH', at, im.width, im.height, gx, round(2 + 2 * (LINE0 + gy * YS))))
            data = raw(im)
            blob += data + bytes(-len(data) % 8)
            at += len(data) + (-len(data) % 8)
        rsimg += b''.join(ent) + bytes(12 * (RSENT - len(ent)))
        assert at <= dst + RSSLOT, (r, hex(at - dst))
        robjs.append((sbunpack.pack(blob), dst))
    rsseq = b''.join(bytes(j['cars'][r]['seq']) for r in range(NRS))
    starts = []
    tblobs = []
    for L in range(LANGS):
        for r in range(NRS):
            t = texts[L][r]
            T = j['tper'][L * NRS + r]  # each description has its own length (period)
            assert t.width == T + 168
            if t.width % 8:  # rows of whole phrases: more wrapped columns
                w = t.width + -t.width % 8
                u = Image.new('RGB', (w, t.height))
                u.paste(t, (0, 0))
                for x in range(t.width, w):
                    u.paste(t.crop((x - T, 0, x - T + 1, t.height)), (x, 0))
                t = texts[L][r] = u
            assert RSTEXT + len(raw(t)) <= RSCARS
            bg = t.getpixel((0, 0))
            blank = [all(t.getpixel((x, y)) == bg for y in range(t.height)) for x in range(T)]
            # the text starts after the longest blank run: it enters at the right edge
            best, run, end = 0, 0, 0
            for x in range(2 * T):
                if blank[x % T]:
                    run += 1
                    if run > best:
                        best, end = run, (x + 1) % T
                else:
                    run = 0
            starts.append(((end - 160) % T, T, t.width))
            tblobs.append(sbunpack.pack(raw(t)))
    xtab = struct.pack('>576H', *(round(XPOS + gx * XS) & 0xfff for gx in range(-256, 320)))
    return scr, sbunpack.pack(strips), robjs, rsimg, rsseq, tblobs, starts, xtab, \
        pano.width, pano.height, road.height, texts[0][0].height


def road(d):
    """-> (rows blob: P rows of 88 16 bpp px, shoulders 0 = transparent; P; table per Jaguar road line:
    word entry base (x256, mod P), long phrase-1 high part, longs phrase-1 low, phrase 2, phrase 3; before
    each group of 8 lines, its rows - 1 and 3 branch objects (below it: the overlay, above it: the next
    group), else the OP reads all the rows at every line: no time left for the 68000 (frames missed) nor
    for the overlay beside the road); the groups)."""
    ns = {'ROOT': ROOT, 'asm': None, 'put': None, 'cart': None, 'ORIG_ROM': None, 'RACERS': 7, '__name__': 'x'}
    exec(compile(open(os.path.join(ROOT, 'patches', '20_tracks.py')).read(), '20_tracks.py', 'exec'), ns)
    p, trows = ns['roadtex'](0)
    rows = b''.join(struct.pack('>88H', *([0] * 6 + r + [0] * 6)) for r in trows)
    im = Image.open(os.path.join(d, 'title0_b0.png')).convert('RGB')
    ys, ws, cs = [], [], []
    for y in range(100, GV + 1):
        xs = [x for x in range(160) if im.getpixel((x, y)) != im.getpixel((0, y))]
        ys.append(y), ws.append(xs[-1] - xs[0] + 1), cs.append((xs[0] + xs[-1] + 1) / 2)
    my, mw = sum(ys) / len(ys), sum(ws) / len(ws)
    a = sum((y - my) * (w - mw) for y, w in zip(ys, ws)) / sum((y - my) ** 2 for y in ys)
    yg, xc = my - mw / a, sum(cs) / len(cs)
    tab = b''
    lines = range(round(LINE0 + YS * G0), round(LINE0 + YS * 144))
    groups = [lines[i:i + 8] for i in range(0, len(lines), 8)][::-1]  # the nearest (widest) rows first
    slot = lambda n: (LIST + 32 * n) >> 3
    over, n = slot(1 + len(lines) + len(groups)), 1  # the overlay's slot; the next one
    bra = lambda yp, cc, link: struct.pack('>Q', link << 24 | cc << 14 | yp << 3 | 3)
    for g in groups:
        tab += struct.pack('>H', len(g) - 1) + bra(3 + 2 * g[-1], 2, over) + bra(1 + 2 * g[0], 1, slot(n + 1 + len(g))) + \
            bra(0x7ff, 0, slot(n + 1))
        n += 1
        for j in g:
            y = (j + 0.5 - LINE0) / YS
            hs = max(1, min(255, round(a * (y - yg) * XS * 32 / 76)))
            xpos = round(XPOS + XS * xc - 44 * hs / 32) & 0xfff
            e = (ns['BK'] / (ns['BHS'] * (y - yg) / (143 - yg)) - ns['BD0'] - 16) / 32
            n += 1
            p2 = xpos | 4 << 12 | 1 << 15 | 22 << 18 | 22 << 28 | 1 << 47  # 16 bpp, 22 phrases, TRANS
            tab += struct.pack('>HIIIII', int(e * 256) % (p * 256), slot(n) >> 8,
                               (slot(n) & 0xff) << 24 | 1 << 14 | (2 + 2 * j) << 3 | 1, p2 >> 32, p2 & 0xffffffff,
                               hs | 0x20 << 8)  # REMAINDER 0: one line (1.0: two)
    return rows, p, tab, len(groups)


# GB end-of-race podium (tools/gbpodium.py, GB 02:724e): background, the 3 racers (GB id I at place P:
# 32x64 opaque, with the background behind), font ($20-$7f, 8x8 opaque), texts typed in a 3-line box
POD = os.path.join(ROOT, 'build', 'gbpodium')
PODXY = [(64, 16), (24, 24), (104, 32)]  # places 1-3
# message pointer tables (bank 2, 6 languages each): kinds 0-3 = place 1, 2, 3, not qualified
# ("number" + the place); 4 next challenge, 5 try again, 6 FUN Cup, 7 FUN Cup + CRAZY CUP ready,
# 8 SUPER Cup, 9 SUPER + CRAZY ready, 10 CRAZY Cup, 11-14 CRAZY Cup + racer unlocked (GB 02:72f7);
# CHAMPIONSHIP: 15 "You earned N points", 16 "no points", 17 place, total and the 8 scores, 18 the
# final place and total (codes 7-$19: gbmenu.s subst)
PODMSG = [0x4b18, 0x4c3b, 0x4d52, 0x4e84, 0x4f6e, 0x503a, 0x50ff, 0x520e, 0x53d0, 0x54eb, 0x56b9,
          0x5ecf, 0x5a22, 0x5c6c, 0x57d4, 0x6621, 0x671f, 0x6879, 0x6f6f, 0x6125, 0x6422]
# 19 / 20: TIME TRIAL (GB 2:739c): the time (code 4), the Turbo bonuses in the race (5) and picked up
# (6); "you did the best time!" (a new record; else the GB's 2nd message $6518 is empty)
TTREC0 = [185, 190, 190, 200, 160, 170, 160, 160, 180]  # GB TIME TRIAL records (s; CB0F BCD m:s)
TTDY, TTDX = 104, (64, 80, 88)  # sign rows / x of the record's 8x8 cells: minutes, seconds (x 72 = ')
PNAMES = 0x46a6  # bank 2: per GB id, 6 language pointers to the racer's name ($ff = next line)
# CRAZY Cup won with GB car c -> car unlocked, message: Slag -> Dastardly, Penelope -> Perfect,
# Ruffcut -> Army Surplus, Ant Hill Mob -> Red Max (GB ids 1 3 7 5 -> CAD5 bits 0 6 4 2)
UNLK = {0: (1, 11), 6: (3, 12), 2: (5, 13), 4: (7, 14)}


def podium():
    """-> (screen, racers (27 x 2048 bytes: id * 3 + place; id 8 = nobody: TIME TRIAL), font (96 x 64 bytes), messages
    (kind * LANGS + language: lines ending with 0, the place for 2, 1 = end), box colour index)."""
    ld = lambda n: Image.open(os.path.join(POD, n + '.png')).convert('RGB')
    bg = ld('bg')
    chars = [ld('char_%d_%d' % (i, k)) for i in range(8) for k in (1, 2, 3)] + [ld('char_8_%d' % k) for k in (2, 2, 3)]
    font = [ld('font_%02x' % c) for c in range(0x20, 0x80)]
    cols = sorted(set(bg.getdata()) | {c for im in chars + font for c in im.getdata()})
    idx = {c: i + 1 for i, c in enumerate(cols)}
    raw = lambda im: bytes(idx[c] for c in im.getdata())
    gb = open(gbrace.ROM, 'rb').read()
    rd = lambda a: gb[0x4000 + a]  # bank 2: 2 * $4000 + a - $4000
    msgs = []
    for t in PODMSG:
        for lang in range(LANGS):
            a = rd(t + 2 * lang) | rd(t + 2 * lang + 1) << 8
            out = b''
            while rd(a) not in (1, 3, 0xff):
                out += bytes([rd(a)])
                a += 1
            msgs.append(out + b'')
    names = []  # GB id * LANGS + language: the name's lines (0 = new line, trailing blanks cut), 1
    for i in range(8):
        t = rd(PNAMES + 2 * i) | rd(PNAMES + 2 * i + 1) << 8
        for lang in range(LANGS):
            a, s = rd(t + 2 * lang) | rd(t + 2 * lang + 1) << 8, b''
            while rd(a):
                s += bytes([rd(a)])
                a += 1
            names.append(b'\x00'.join(x.rstrip() for x in s.split(b'\xff')) + b'\x01')
    return screen(bg, cols), b''.join(map(raw, chars)), b''.join(map(raw, font)), msgs, idx[(248, 248, 248)], names


SIGNA, SIGNB = 0x100000, 0x105000  # sign selects: the current and the next sign (160x128 8 bpp)
CROPB = 0x10a000  # Muttley crops: 3 buffers of $2000 (a crop is shown 2 frames after it is unpacked)
SLIDES = [[(0, 128), (1, 64), (2, 128)], [(3, 128), (4, 128), (5, 64)], [(6, 0)], [(7, 128), (8, 128), (9, 128)]]


def signsel(d):
    """Challenge and TIME TRIAL course selects (tools/gbmenus.py signs()): -> (backgrounds without the
    sign: challenge per language, then TIME TRIAL per language (their headers), the sign images (FUN
    0-2, SUPER 3-5, CRAZY locked 6, unlocked 7-9, TIME TRIAL 10-18; rows SG0..SG1, packed), Muttley's
    crops (packed, width, height), the transition (per frame: old sign x, new sign x ($8000 none), crop
    (-1 none), crop GB x, crop YPOS), its first YPOS). One palette for all (closest colours merged)."""
    j = json.load(open(os.path.join(d, 'signs.json')))
    sg0, sg1 = j['sg']
    ld = lambda n: Image.open(os.path.join(d, n + '.png')).convert('RGB')

    def blank(im):
        im = im.copy()
        for y in range(sg0, sg1):
            c = im.getpixel((0, y))
            for x in range(160):
                im.putpixel((x, y), c)
        return im
    bgs = [blank(ld('chal%d_0' % L)) for L in range(LANGS)] + [blank(ld('tthdr%d' % L)) for L in range(LANGS)]
    ttd = [ld('sign_ttd%d' % k) for k in range(9)]
    signs = [ld('sign_fun%d' % i) for i in range(3)] + [ld('sign_super%d' % i) for i in range(3)] +         [ld('sign_crazyL')] + [ld('sign_crazy%d' % i) for i in range(3)] + [ld('sign_tt%d' % k) for k in range(9)]
    strip = Image.open(os.path.join(d, 'sign_trans.png')).convert('RGBA')
    crops, y = [], 0
    for w, h in j['crops']:
        crops.append(strip.crop((0, y, w, y + h)))
        y += h
    cols = set()
    for im in bgs + signs + ttd:
        cols |= set(im.getdata())
    for im in crops:
        cols |= {c[:3] for c in im.getdata() if c[3]}
    cols = sorted(cols)
    merge = {}
    while len(cols) > 255:  # closest pairs merged
        dist, a, b = min((sum(abs(p - q) for p, q in zip(a, b)), a, b) for n, a in enumerate(cols) for b in cols[n + 1:])
        cols.remove(b)
        merge = {k: (a if v == b else v) for k, v in merge.items()}
        merge[b] = a
    idx = {c: i + 1 for i, c in enumerate(cols)}
    ix = lambda c: idx[merge.get(c, c)]
    scr = []
    for bg in bgs:
        bg2 = bg.copy()
        bg2.putdata([merge.get(c, c) for c in bg.getdata()])
        scr.append(screen(bg2, cols))
    sblobs = [sbunpack.pack(bytes(ix(c) for c in im.getdata())) for im in signs]
    cblobs = [(sbunpack.pack(bytes(ix(c[:3]) if c[3] else 0 for c in im.getdata())), im.width, im.height) for im in crops]
    yp = lambda gy: round(2 + 2 * (LINE0 + gy * YS))
    # the GB moves the signs 4 px every 2nd frame (9 px jumps at 30 Hz once scaled): a held frame gets
    # its neighbours' midpoint, the old sign always, the new one only with Muttley's crop moving alike
    o, tr = j['trans'], [list(t) for t in j['trans']]
    for i in range(1, len(o) - 1):
        a, n, b = o[i - 1], o[i], o[i + 1]
        if None not in (n[0], b[0]) and a[0] == n[0] != b[0]:
            tr[i][0] = (n[0] + b[0]) // 2
        if None not in (n[1], b[1]) and a[1] == n[1] != b[1] and (n[4] < 0 or (
                0 <= b[4] and a[2] == n[2] and b[2] - n[2] == b[1] - n[1])):
            tr[i][1] = (n[1] + b[1]) // 2
            tr[i][2] += (b[1] - n[1]) // 2
    trans = b''.join(struct.pack('>hhhhH', 0x8000 - 0x10000 if xa is None else xa, 0x8000 - 0x10000 if xb is None else xb,
                                 k, cx, yp(sg0 + cy)) for xa, xb, cx, cy, k in tr)
    # the record digits (tools/gbmenus.py tt_digits: the signs with other records): every capture
    # = the GB default sign + these cells, each digit's cell the same wherever it is
    glyphs = {}
    for k in range(9):
        for im, rec in ((signs[10 + k], TTREC0[k]), (ttd[k], k * 60 + (k % 6) * 10 + 9 - k)):
            for x, dg in zip(TTDX, (rec // 60, rec % 60 // 10, rec % 10)):
                c = list(im.crop((x, TTDY, x + 8, TTDY + 8)).getdata())
                assert glyphs.setdefault(dg, c) == c, (k, x, dg)
        diff = [(x, y) for y in range(sg1 - sg0) for x in range(160) if signs[10 + k].getpixel((x, y)) != ttd[k].getpixel((x, y))]
        assert diff and all(TTDY <= y < TTDY + 8 and any(x0 <= x < x0 + 8 for x0 in TTDX) for x, y in diff), k
    assert sorted(glyphs) == list(range(10))
    ttdig = bytes(ix(c) for d in range(10) for c in glyphs[d])
    return scr, sblobs, cblobs, trans, len(j['trans']), yp(sg0), sg1 - sg0, ttdig


FSIGN, FCAR = 0x100000, 0x106000  # = gbmenu.s fall: the sign (160x144), the car images ($1000 each)


def fall(d):
    """TIME OVER / RETRY signs and their fall (tools/gbmenus.py tover): -> (the gradient screen, its
    palette = all the colours; sign blobs (TIME OVER per language, then RETRY, then OPTIONS; 160x144, 0 where the
    sign is gradient: the screen's line colours show through), car images (blob, phrases, rows, YPOS;
    x from 0, 0 = transparent), frame table (.w wy: sign lines 144 - wy.. on lines 0..wy - 1, .w car
    (-1: none), .w its GB x))."""
    j = json.load(open(os.path.join(d, 'fall.json')))
    ld = lambda n: Image.open(os.path.join(d, n + '.png'))
    bg = ld('fall_bg').convert('RGB')
    signs = [ld('%s%d' % (k, L)).convert('RGB') for k in ('tover', 'retry', 'opt') for L in range(LANGS)]
    cars = [ld('fall_car%d' % k).convert('RGBA') for k in range(len(j['y0']))]
    cols = set(bg.getdata())
    for im in signs:
        cols |= set(im.getdata())
    for im in cars:
        cols |= {c[:3] for c in im.getdata() if c[3]}
    cols = sorted(cols)
    idx = {c: i + 1 for i, c in enumerate(cols)}
    g = list(bg.getdata())
    sblobs = [sbunpack.pack(bytes(0 if c == b else idx[c] for c, b in zip(im.getdata(), g))) for im in signs]
    yp = lambda gy: round(2 + 2 * (LINE0 + gy * YS))
    crec = []
    for im, y0 in zip(cars, j['y0']):
        w8 = -(-im.width // 8) * 8
        assert w8 * im.height <= 0x1000
        px = bytearray(w8 * im.height)
        for i, c in enumerate(im.getdata()):
            if c[3]:
                px[i // im.width * w8 + i % im.width] = idx[c[:3]]
        crec.append((sbunpack.pack(bytes(px)), w8 // 8, im.height, yp(y0)))
    return screen(bg, cols), sblobs, crec, b''.join(struct.pack('>hhh', *e) for e in j['frames'])


# GB screens after a won cup (tools/gbending.py): RAM of the ending's images (racer select / sign
# select RAM, free then): its 2 scenery strips, the racer's text, its car images; then (the ending
# over) THE END's strips and sprites over them
EBR, ETR, ECR, ERAMEND = 0x100000, 0x10b000, 0x10f000, 0x130000
TBR, TSR = 0x100000, 0x10e000
ESONG, TSONG = 6, 5  # GB bank $21 songs: the ending and credits, THE END (PASSWORD: 1)


def ending(d):
    """-> dict: screens (16 PASSWORD, white, ending / THE END backgrounds, 26 credits pages), the
    credits' clip (from white to the first page), and the symbols of gbmenu.s ending.
    One palette for the ending and THE END (backgrounds, strips, texts, cars, sprites)."""
    import gbending
    j = json.load(open(os.path.join(d, 'ending.json')))
    ld = lambda n: Image.open(os.path.join(d, n + '.png'))
    gid = lambda r: (1 - r) & 7  # Jaguar racer -> GB id (C1C3)
    out = dict(screens=[screen(ld('pw%d' % k).convert('RGB')) for k in range(16)])
    out['screens'].append(screen(Image.new('RGB', (160, 144), (255, 255, 255))))
    ebg, tbg = ld('end_bg').convert('RGB'), ld('endt_bg').convert('RGB')
    eb = [ld('end_band%d' % k).convert('RGB') for k in range(2)]
    tb = [ld('endt_band%d' % k).convert('RGB') for k in range(2)]
    texts = {(L, r): ld('end_text%d_%d' % (L, gid(r))).convert('RGB') for L in range(LANGS) for r in range(8)}
    ncar = {r: 1 + max(s[0] for s in j['car'][str(gid(r))]) for r in range(8)}
    cars = {r: [ld('end_car%d_%d' % (gid(r), k)).convert('RGBA') for k in range(ncar[r])] for r in range(8)}
    nspr = 1 + max(s[0] for s in j['endt_seq'])
    sprs = [ld('endt_spr_%d' % k).convert('RGBA') for k in range(nspr)]
    cols = set()
    for im in [ebg, tbg] + eb + tb + list(texts.values()):
        cols |= set(im.getdata())
    for im in [c for cs in cars.values() for c in cs] + sprs:
        cols |= {c[:3] for c in im.getdata() if c[3]}
    cols = sorted(cols)
    assert len(cols) <= 255, len(cols)
    ix = {c: i + 1 for i, c in enumerate(cols)}
    raw = lambda im: bytes(ix[c[:3]] if (len(c) < 4 or c[3]) else 0 for c in im.getdata())
    out['screens'] += [screen(ebg, cols), screen(tbg, cols)]
    out['screens'] += [screen(ld('cred%d' % k).convert('RGB')) for k in range(len(j['cred']['pages']))]
    yp = lambda gy: round(2 + 2 * (LINE0 + gy * YS))
    xp = lambda gx: round(XPOS + gx * XS) & 0xfff

    def bands(strips, rows, at, end):
        """strips -> (packed blob at RAM at, descriptors: 2 x (RAM, width, rows, YPOS))"""
        blob, desc = b'', b''
        for im, (y0, y1) in zip(strips, rows):
            assert im.width % 8 == 0 and im.width >= 256 + 168
            desc += struct.pack('>IHHH', at + len(blob), im.width, y1 - y0, yp(y0))
            blob += raw(im)
        assert at + len(blob) <= end, hex(at + len(blob))
        return cart(sbunpack.pack(blob)), cart(desc)

    def images(ims, seq, at, end):
        """sprite images -> (packed blob at RAM at, table (RAM, width, height), per frame (image, XPOS,
        YPOS))"""
        blob, tab = b'', b''
        for im in ims:
            tab += struct.pack('>IHH', at + len(blob), im.width, im.height)
            blob += raw(im)
        assert at + len(blob) <= end, hex(at + len(blob))
        recs = b''.join(struct.pack('>hHH', k, xp(x), yp(y)) for k, x, y in seq)
        return struct.pack('>III', cart(sbunpack.pack(blob)), cart(tab), cart(recs))

    # scenery columns per frame (gbmenu.s band: the strip column at GB x 0 = -offset mod 256):
    # measured offsets = the formulas (ending: hills 1 px / 2 frames, ground 1 px / frame; THE END:
    # the same until frame 192, then still), checked on the capture
    n_end = max(v[0] for v in j['text'].values())
    efun = [lambda f: (f + 1) >> 1, lambda f: f]
    tfun = [lambda f: min(f, 192) >> 1, lambda f: min(f, 192)]
    for fun, offs in ((efun, j['end_off']), (tfun, j['endt_off'])):
        for fn, off in zip(fun, offs):
            assert all(fn(f) == o for f, o in enumerate(off)), off[:20]
    escn = b''.join(struct.pack('>HH', *(-fn(f) & 255 for fn in efun)) for f in range(n_end))
    tscn = b''.join(struct.pack('>HH', *(-fn(f) & 255 for fn in tfun)) for f in range(len(j['endt_seq'])))
    eblob, edesc = bands(eb, gbending.E_BANDS[:2], EBR, ETR)
    tblob, tdesc = bands(tb, gbending.T_BANDS, TBR, TSR)
    # texts: the bar blank until frame F0 (the GB writes the letters as they enter), then 1 px / frame:
    # column at GB x 0 = f - F0 (checked until the text has gone); the strip padded with the bar's
    # colour to the scene's last frame + 168
    etxt = b''
    for L in range(LANGS):
        for r in range(8):
            n, base, off = j['text']['%d_%d' % (L, gid(r))]
            f0 = next(f for f, o in enumerate(off) if o) - 1
            assert base == 0 and all(o == -max(0, f - f0) or o == off[-1] for f, o in enumerate(off)), (L, r)
            t = texts[L, r]
            w = max(t.width, n - f0 + 168)
            w += -w % 8
            u = Image.new('RGB', (w, t.height), t.getpixel((0, 0)))
            u.paste(t, (0, 0))
            assert ETR + w * t.height <= ECR
            etxt += struct.pack('>IHHHH', cart(sbunpack.pack(raw(u))), n, w, f0, 0)
    def cycle(seq):
        """the car's records (captured in English) continued to n_end frames by their period (the
        longer texts of other languages)"""
        s0 = next(f for f, s in enumerate(seq) if s[0] >= 0)
        per = next(p for p in range(8, 400) if all(seq[f] == seq[f - p] for f in range(s0 + p, len(seq))))
        seq = list(seq)
        while len(seq) < n_end:
            seq.append(seq[-per])
        return seq
    ecar = b''.join(images(cars[r], cycle([tuple(s) for s in j['car'][str(gid(r))]]), ECR, ERAMEND) for r in range(8))
    tspr = images(sprs, j['endt_seq'], TSR, ERAMEND)
    img, pal, nf, n = clip(os.path.join(d, 'cred_fade.png'), None)
    cr = j['cred']
    assert cr['pages'] == [256 * k for k in range(len(cr['pages']))], cr['pages']
    out['syms'] = dict(EBLOB=eblob, EDESC=edesc, ESCN=cart(escn), TBLOB=tblob, TDESC=tdesc, TSCN=cart(tscn),
                       NTEND=len(j['endt_seq']), ETXT=cart(etxt), ECAR=cart(ecar), TSPR=cart(tspr),
                       YP_ETXT=yp(gbending.E_BANDS[2][0]), ETH=gbending.E_BANDS[2][1] - gbending.E_BANDS[2][0],
                       EBR=EBR, ETR=ETR, ECR=ECR, TBR=TBR, TSR=TSR, ECLIP=cart(struct.pack('>IIHH', cart(img), cart(pal), nf, n)),
                       NCRED=len(cr['pages']), CREDLAST=cr['end'] - cr['pages'][-1], ESONG=ESONG, TSONG=TSONG)
    return out


def apply(mods):
    m = mods[MENU]
    d = os.path.join(ROOT, 'build', 'gbmenu')
    bg, ovl, gtab, g0 = title(d)
    rows, p, tab, nj = road(d)
    scr = [bg] + [screen(Image.open(os.path.join(d, s + '.png')).convert('RGB')) for s in SHOTS]
    p2 = XPOS | 3 << 12 | 1 << 15 | 20 << 18 | 20 << 28  # 8 bpp, pitch 1, 20 phrases wide
    boots = b''
    for name, blank in CLIPS:
        img, pal, nf, n = clip(os.path.join(d, 'boot_%s.png' % name), blank)
        boots += struct.pack('>IIHH', cart(img), cart(pal), nf, n)
    isky, iimg, itab, irec, isrec, inf, sign1 = intro(d)
    assert len(scr) == T_OPT
    mscr, mtab, mblobs, optrec, pwsyms = modes(d, len(itab) // 16)
    scr += mscr
    assert len(scr) == T_RS
    (rscr, rstrips, robjs, rsimg, rsseq, rtexts, rstarts, xtab, pw, ph, rh, th) = racers(d)
    scr += rscr
    sscr, sblobs, cblobs, strans, ntrans, ypsign, srows, ttdig = signsel(d)
    t_sbg = len(scr)
    scr += sscr
    fscr, fsigns, fcars, ftab = fall(d)
    t_fall = len(scr)
    scr.append(fscr)
    end = ending(os.path.join(ROOT, 'build', 'gbending'))
    t_pw = len(scr)
    scr += end['screens']
    scr.append(isky)  # last screen id = the intro sky
    yp = lambda gy: round(2 + 2 * (LINE0 + gy * YS))
    pscr, pchars, pfont, pmsgs, pbox, pnames = podium()
    syms = dict(**pwsyms, **end['syms'], T_PW=t_pw, T_WHITE=t_pw + 16, T_EBG=t_pw + 17, T_TBG=t_pw + 18,
                T_CRED=t_pw + 19, T_INTRO=len(scr) - 1, T_LANG=T_LANG, T_OPT=T_OPT, T_RS=T_RS,
                RSB=RSB, RSTEXT=RSTEXT, RSSTRIPS=cart(rstrips), RSOBJS=cart(b''.join(struct.pack('>II', cart(b), dst) for b, dst in robjs)), RSIMG=cart(rsimg),
                RSSEQ=cart(rsseq), XTAB=cart(xtab), NRS=NRS, UNLOCK0=sum(1 << r for r in range(8) if r not in LOCKED),
                RSTXT=cart(b''.join(struct.pack('>IHHH', cart(b), *st) + bytes(2) for b, st in zip(rtexts, rstarts))),
                PW=pw, PH=ph, RH=rh, TH=th, YP_PANO=yp(49), YP_ROAD=yp(120), YP_TEXT=yp(136),
                RSROAD=RSB + pw * ph, RSCARS=RSCARS, OPTREC=cart(optrec),
                PBLOBS=cart(struct.pack('>%dI' % LANGS, *(cart(b) for b in mblobs))), PATCH=PATCH,
                MODESLOT=cart(struct.pack('>4h', *MODESLOT)), ENDSLOTS=cart(struct.pack('>9h', *ENDSLOTS)),
                CHAMPSLOTS=cart(struct.pack('>9h', *CHAMPSLOTS)),
                PNAMES=cart(struct.pack('>%dI' % len(pnames), *(cart(t) for t in pnames))),
                IIMG=cart(struct.pack('>4I', *(cart(b) for b in iimg))), IMGTAB=cart(itab + mtab),
                IREC=cart(irec), SREC=cart(isrec), NIF=inf, SIGN1=sign1, OVB=OVB,
                BOOTS=cart(boots), NBOOT=len(CLIPS), SCREENS=cart(struct.pack('>%dI' % len(scr), *(cart(sbunpack.pack(s)) for s in scr))),
                OVLS=cart(struct.pack('>5I', *(cart(sbunpack.pack(o)) for o in ovl))),
                ROWSDATA=cart(sbunpack.pack(rows)), ROADTAB=cart(tab), NJ=nj, PMOD=p * 256, SPEED=SPEED,
                GTAB=cart(gtab), GIDX=g0, NG=NG, GLOOP=GLOOP, FIRST=cart(struct.pack('>3h', *FIRST)),
                CHSLOTS=cart(struct.pack('>9h', *CHSLOTS)),
                CARDS=cart(struct.pack('>36h', *CARDS)),
                P1LOW=143 << 14 | YPOS << 3 | 1, P2HI=p2 >> 32, P2HIT=(p2 | 1 << 47) >> 32,
                P2LO=p2 & 0xffffffff, P3LO=HS | VS << 8 | VS << 16,
                PODBG=cart(sbunpack.pack(pscr)), PODCH=cart(pchars), PODFONT=cart(pfont), BOXW=pbox, PLANGS=LANGS,
                PODMSG=cart(struct.pack('>%dI' % len(pmsgs), *(cart(t) for t in pmsgs))),
                PODXY=cart(struct.pack('>3H', *(160 * y + x for x, y in PODXY))),
                UNLK=cart(b''.join(struct.pack('>hH', *UNLK.get(c, (-1, 0))) for c in range(8))),
                T_SBG=t_sbg, T_FALL=t_fall, FSIGN=FSIGN, FCAR=FCAR, YP_FALL=yp(0), NFALL=len(ftab) // 6, NFCAR=len(fcars),
                FSIGNS=cart(struct.pack('>%dI' % len(fsigns), *(cart(b) for b in fsigns))), FALLTAB=cart(ftab),
                FCARS=cart(b''.join(struct.pack('>IHHH', cart(b), w, h, y) for b, w, h, y in fcars)),
                SIGNS=cart(struct.pack('>%dI' % len(sblobs), *(cart(b) for b in sblobs))),
                SCROPS=cart(b''.join(struct.pack('>IHH', cart(b), w, h) for b, w, h in cblobs)), STRANS=cart(strans),
                NTRANS=ntrans, YP_SIGN=ypsign, SROWS=srows, SIGNA=SIGNA, SIGNB=SIGNB, CROPB=CROPB,
                TTDIG=cart(ttdig), TTD0=TTDY * 160 + TTDX[0], TTREC0=cart(struct.pack('>9H', *TTREC0)),
                SLIDES=cart(b''.join(struct.pack('>H', len(sl)) + b''.join(struct.pack('>HH', *e) for e in sl) + bytes(4 * (3 - len(sl))) for sl in SLIDES)))
    code = cart(asm('gbmenu.s', **syms))
    assert m[0x846e - 0x8000:0x8476 - 0x8000] == bytes.fromhex('4a7820ae6b002e8a')  # menu loop entry
    put(m, 0x846e, struct.pack('>HI', 0x4ef9, code))  # jmp gbmenu
    assert m[0x830e - 0x8000:0x8312 - 0x8000] == bytes.fromhex('660002f8')  # bne.w $8608 (resume)
    put(m, 0x830e, bytes.fromhex('4e714e71'))
    # Burnout copyright screen gone (the GB logos follow in gbmenu): empty texts, no fade-in
    b = mods[BOOTMOD]
    for a in (0x9838, 0x9897):  # the two texts ($9910 = one of them)
        assert b[a - 0x8000:a - 0x7ffe] == bytes.fromhex('0e0f'), hex(a)
        put(b, a, b'\0')
    assert b[0x803a - 0x8000:0x8040 - 0x8000] == bytes.fromhex('33fc00010000')  # move.w #1,$9918.l (fade in)
    put(b, 0x803c, b'\0\0')
