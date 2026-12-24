"""GB race HUD instead of Super Burnout's (src/hud.s; captured by tools/gbhud.py -> build/gbhud).
Burnout's 1P GPU program ends each race OP list (GPU `$f03e74`) with a copy of its HUD bitmap
object (16 bytes, template at ($6d3fc): double-buffered bitmaps `$bb070`/`$be870` holding laps,
times, position, map, rev counter and speed). That copy is replaced by a copy of SRC (24 bytes:
one scaled 8 bpp bitmap at the menus' scale, GB 160x48 at the GB's place, LINK = STOP) and the
68000 HUD update (`$c268`, every frame) first jumps to hud.s, which refreshes SRC (the OP rewrites
scaled objects) and redraws the bitmap. Burnout keeps drawing its own HUD into its unshown buffers.
Colours: CLUT 242-255 (Burnout's HUD block 241-255, loaded once at race start: rewritten every
frame): the shared colours, then the racer's portrait colours; 240 / 241: the wipe (wipe()). GB facts used: TIME = arcade start value
per course and difficulty (bank $31 race records, BCD: GB C1C6 = Burnout `$204a`: 0 BABY, 1 PRO,
2 KAMIKAZE), -1 per second, +65 per lap; POS = FIRST, n/8, LAST (ENDURANCE: n/L,
L = racers left).
"""
import json, os, re, struct
from PIL import Image

RACE = 0x99e4b0
HB = 0x160000  # = hud.s HB (SRC = HB - 32)
GPU1 = (0x12100, 0xf03000)  # = 10_cars.py: 1P GPU program (module address, GPU address)
# The HUD object's links (STOP, CDOBJ, WOBJ): same address bits 3-10, so that a new link is one 16-bit write: the GPU
# may copy SRC at that very moment, a half new link ($161f50) sent the OP into endless garbage (0.2 s freeze)
STOP = 0x164700  # the list's end, written by 90_racers.py's entry stub (free race RAM)
HS, VS, XPOS, YPOS = 0x46, 0x35, 1, 2 + 2 * 12  # = 30_menu.py: GB pixels at the race screen's scale
# arcade TIME start per GB course (slot = course), per $204a (BABY, PRO, KAMIKAZE)
TSTART = [(99, 89, 87), (99, 95, 95), (89, 79, 77), (94, 84, 82), (99, 89, 87), (92, 82, 80),
          (99, 89, 87), (90, 80, 78), (94, 84, 82)]
KMHK = (45, 28)  # speed x K / 1024: Burnout's full speed (~3370) -> GB 148 km/h / 92 mph
ICON = 254  # CLUT entries 254, 255: the held item icon's own colours (portraits use 242..253)
HUD0 = 242  # the HUD's first CLUT entry (240 / 241: the wipe's dark / light, 1 bpp INDEX 120)
SHARED = ('bonus', 'kmh', 'mph', 'speed', 'tens', 'units', 'posn', 'poss', 'last', 'first', 'ttdig', 'colon')


CDX, CDY, CDW, CDH = 56, 32, 104, 68  # = tools/gbcount.py BOX: the countdown's GB area
CDB, CDOBJ = 0x162000, 0x161f00  # the bolts' bitmaps and the scaled object (32-byte aligned) in free race RAM
WOBJ = 0x163f00  # the wipe's scaled object (free race RAM)
assert STOP & 0x7f8 == CDOBJ & 0x7f8 == WOBJ & 0x7f8
WH = 180  # rows: past the GB screen's 144 (its 32-row pattern goes on) to the display's last line, PAL's too (287)


def wipe(p1, p2):
    """GB wipe from a lost race to the TIME OVER / RETRY sign (tools/gbmenus.py wipe) for hud.s: WBIT (the
    2-colour pattern as 1 bpp, 192 px: 3 phrases, 1 = light, WH rows), WIPET (per frame: XPOS of its left edge,
    dark, light RGB16), WOT (WOBJ: scaled 1 bpp, CLUT 240 / 241, opaque, XPOS 0), OBJ3 (the HUD
    object linked to WOBJ), WOF (at full cover, x 0: the wipe alone, CLUT ICON / ICON + 1, copied to
    SRC). Past the GB screen's right edge = past the display. WIPES / NST: the GB's start (PyBoy, card ->
    race, frames 4630-4849, measured 2026-12-05): the same pattern at full cover fades in from white
    (each channel min(248, final + 8 x steps left), a step per 2 frames: 62 frames), then its left
    edge moves right 1 GB px per frame (158 frames); hud.s from the race's first frame."""
    d = os.path.join(ROOT, 'build', 'gbmenu')
    fr = json.load(open(os.path.join(d, 'wipe.json')))
    n = int(re.search(r'^WIPEN\s+equ\s+(\d+)', open(os.path.join(ROOT, 'src', 'ram.inc')).read(), re.M)[1])
    assert len(fr) == n, (len(fr), n)
    px = Image.open(os.path.join(d, 'wipe.png')).convert('L').load()
    bits = bytes(sum(128 >> i for i in range(8) if px[(x + i) % 160 if x + i < 160 else x + i - 32, y if y < 144 else y - 64])
                 for y in range(WH) for x in range(0, 192, 8))
    tab = b''.join(struct.pack('>HHH', XPOS + round(e * HS / 32), rgb16(dk), rgb16(lt)) for e, lt, dk in fr)
    lt, dk = (248, 176, 104), (152, 80, 32)
    # its first 11 (white) frames dropped: the GB's white lasts 45 frames (PyBoy 4878-4923) = our race
    # load (~30 frames in VJ) + the 26 white frames here - 11; shortcut: VJ's load time, measure it on the console
    fade = [[min(248, c + 8 * ((61 - f) // 2)) for c in (dk + lt)] for f in range(11, 62)]
    st = [struct.pack('>HHH', XPOS, rgb16(c[:3]), rgb16(c[3:])) for c in fade]
    st += [struct.pack('>HHH', XPOS + round(e * HS / 32), rgb16(dk), rgb16(lt)) for e in range(1, 159)]
    wb = ramcode(bits)  # from the cart, the OP starved the 68000: Mississippi's start ran over 1/60 s
    w0 = (wb >> 3) << 43 | (STOP >> 3) << 24 | WH - 1 << 14 | YPOS << 3 | 1
    w1 = 1 << 15 | 3 << 18 | 3 << 28 | (240 >> 1) << 38  # 1 bpp, 3 phrases, INDEX: CLUT 240 / 241
    o0 = (HB >> 3) << 43 | (WOBJ >> 3) << 24 | 47 << 14 | YPOS << 3 | 1
    return dict(WOBJ=WOBJ, WIPET=cart(tab), WIPES=cart(b''.join(st)), NST=len(st),
                WOT=cart(struct.pack('>QQQ', w0, w1, p2)), OBJ3=cart(struct.pack('>QQQ', o0, p1, p2)),
                WOF=cart(struct.pack('>QQQ', w0, w1 | (ICON >> 1) - (240 >> 1) << 38, p2)), WXFULL=XPOS)


def countdown(cd, ims, cm):
    """GB countdown symbols for hud.s: CDIMG (per image its CDOBJ, 24 bytes: 8 bpp in the cart at the GB
    place, same scale as the HUD), CDSEQ (image or -1 per frame), NCD, CDGO, OBJ2 (the HUD object
    linked to CDOBJ)."""
    p2 = HS | VS << 8 | VS << 16
    recs = b''
    for (x, y), im in zip(cd['frames'], ims):
        w = -(-im.width // 8) * 8
        box = Image.new('RGBA', (w, im.height))
        box.paste(im, (0, 0))
        a = cart(bytes(cm[c[:3]] if c[3] else 0 for c in box.getdata()))
        q0 = (a >> 3) << 43 | (STOP >> 3) << 24 | im.height - 1 << 14 | (YPOS + 2 * round(y * VS / 32)) << 3 | 1
        q1 = (XPOS + round(x * HS / 32)) & 0xfff | 3 << 12 | 1 << 15 | (w // 8) << 18 | (w // 8) << 28 | 1 << 47
        recs += struct.pack('>QQQ', q0, q1, p2)
    p0 = (HB >> 3) << 43 | (CDOBJ >> 3) << 24 | 47 << 14 | YPOS << 3 | 1
    p1 = XPOS | 3 << 12 | 1 << 15 | 20 << 18 | 20 << 28 | 1 << 47
    return dict(CDIMG=cart(recs), CDSEQ=cart(bytes(v & 0xff for v in cd['seq'])), NCD=len(cd['seq']), CDGO=cd['go'],
                OBJ2=cart(struct.pack('>QQQ', p0, p1, p2)), CDB=CDB, CDOBJ=CDOBJ)


import gbrace
GBROM = gbrace.ROM


def bolt(white, p2):
    """GB lightning bolts (item 13, 01:4555; tools/gbitems.py) for hud.s: BIMG (the small then the big
    bolt, 8 bpp, rows padded to phrases: copied into CDB by cdstart),
    BLEN, BOT (7 x 24 bytes: CDOBJ per road.s BOLTV + 3, -3..3: - small, + big at place |v|: 1 centre,
    2 left, 3 right = the centre's x + the place table 01:4693's x offsets), BCOL (their 2 blues:
    CLUT 240 / 241, the wipe's, free while racing; white = the HUD's)."""
    d = os.path.join(ROOT, 'build', 'gbitems')
    at = json.load(open(os.path.join(d, 'bolts.json')))
    place = open(GBROM, 'rb').read()[0x4693:0x4699:2]  # bank 1: x of places 1-3
    blues = [(200, 208, 248), (152, 160, 248)]
    cm = {(248, 248, 248): white, blues[0]: 240, blues[1]: 241}
    img, bot = b'', [bytes(24)] * 7
    for v in (-1, 1):
        im = Image.open(os.path.join(d, 'bolt%d.png' % v)).convert('RGBA')
        w = -(-im.width // 8) * 8
        data = b''.join(bytes(cm[im.getpixel((x, y))[:3]] if x < im.width and im.getpixel((x, y))[3] else 0
                              for x in range(w)) for y in range(im.height))
        a = CDB + len(img)
        img += data
        x0, y0 = at[str(v)]
        for k in (1, 2, 3):
            x = x0 + place[k - 1] - place[0]
            q0 = (a >> 3) << 43 | (STOP >> 3) << 24 | im.height - 1 << 14 | (YPOS + 2 * round(y0 * VS / 32)) << 3 | 1
            q1 = (XPOS + round(x * HS / 32)) | 3 << 12 | 1 << 15 | (w // 8) << 18 | (w // 8) << 28 | 1 << 47
            bot[3 + v * k] = struct.pack('>QQQ', q0, q1, p2)
    assert len(img) <= CDW * CDH and len(img) % 4 == 0, len(img)
    return dict(BIMG=cart(img), BLEN=len(img), BOT=cart(b''.join(bot)), BCOL=rgb16(blues[0]) << 16 | rgb16(blues[1]))


def places(cm, p2):
    """GB "1ST" / "2ND" / "3RD" from the line to the wipe (tools/gbcount.py places) for hud.s place:
    the 3 images, 8 bpp, rows padded to phrases, in race RAM (copied at the line, the picture jumped),
    POT (3 x 24 bytes: CDOBJ per place, LINK = STOP), POTW (the same linked to the wipe's WOBJ: drawn
    below it). Colours: black and orange, both shared HUD colours."""
    d = os.path.join(ROOT, 'build', 'gbcount')
    at = json.load(open(os.path.join(d, 'places.json')))
    pot, potw = b'', b''
    for k, (x, y) in enumerate(at, 1):
        im = Image.open(os.path.join(d, 'place%d.png' % k)).convert('RGBA')
        w = -(-im.width // 8) * 8
        a = ramcode(b''.join(bytes(cm[im.getpixel((i, j))[:3]] if i < im.width and im.getpixel((i, j))[3] else 0
                                   for i in range(w)) for j in range(im.height)))
        q1 = (XPOS + round(x * HS / 32)) | 3 << 12 | 1 << 15 | (w // 8) << 18 | (w // 8) << 28 | 1 << 47
        for link in (STOP, WOBJ):
            q0 = (a >> 3) << 43 | (link >> 3) << 24 | im.height - 1 << 14 | (YPOS + 2 * round(y * VS / 32)) << 3 | 1
            q = struct.pack('>QQQ', q0, q1, p2)
            pot, potw = (pot + q, potw) if link == STOP else (pot, potw + q)
    return dict(POT=cart(pot), POTW=cart(potw))


def race_start(m, cdstart):
    """GB start (user 2026-11-30): no camera fly-in, no "ready, set, go" voice, the GB's 3 2 1, no
    burnout at the start."""
    for a in (0xc012, 0xc056):  # racers 0 / 1 +$5e = 2: the camera flies in from $3200 behind
        assert m[a - 0x8000:a - 0x7ffa] == bytes.fromhex('317c0002005e'), hex(a)
        put(m, a + 2, struct.pack('>H', 0))
    for a in (0xbfe4, 0xc028):  # camera +$40 = +$24 - $3200 -> + 0
        assert m[a - 0x8000:a - 0x7ffa] == bytes.fromhex('94bc00003200'), hex(a)
        put(m, a + 2, struct.pack('>I', 0))
    # $8668-$868e: sound $e "ready", 60 frames, $12 "set", 60 frames, $2 "go" -> jsr cdstart (hud.s:
    # the GB countdown until its start frame) / bra.s $868e
    assert m[0x8668 - 0x8000:0x868e - 0x8000].startswith(bytes.fromhex('700e610059cc703b'))
    put(m, 0x8668, struct.pack('>HIH', 0x4eb9, cdstart, 0x6000 | (0x868e - 0x8670)))
    # start-line pose: before the start, a player at speed 0 gets +$5a = 1 and the sequence $1a648
    # ($a67e-$a710), which keeps the car still ~2 s after the start until it ends -> skipped
    assert m[0xa67e - 0x8000:0xa684 - 0x8000] == bytes.fromhex('4ab90006ba18')  # tst.l $6ba18 (speed)
    put(m, 0xa67e, struct.pack('>HH', 0x6000, 0xa712 - 0xa680))  # bra.w $a712
    # burnout at the start: accelerating below speed $640 runs $b356 (skid marks, smoke) -> nothing
    assert m[0xa3e8 - 0x8000:0xa3ec - 0x8000] == bytes.fromhex('61000f6c')  # bsr.w $b356
    put(m, 0xa3e8, bytes.fromhex('4e714e71'))


def rgb16(c):
    return (c[0] >> 3) << 11 | (c[2] >> 3) << 6 | (c[1] >> 3) << 1 | 1


def apply(mods):
    m = mods[RACE]
    h = json.load(open(os.path.join(ROOT, 'build', 'gbhud', 'hud.json')))

    stiles = [px for x, y, px in h['bonus']] + [px for k in SHARED[1:] for px in h[k]] + [px for fr in h['ring'] for px in fr]
    shared = sorted({tuple(c) for t in stiles for c in t if c})
    cmap = {c: HUD0 + i for i, c in enumerate(shared)}
    pals, ports = b'', []
    for por in h['portrait']:  # the racer's 3 faces (hud.s face)
        own = sorted({tuple(c) for f in por for x, y, t in f for c in t if c} - set(shared))
        cols = shared + own
        assert len(cols) <= ICON - HUD0, len(cols)
        pals += struct.pack('>15H', *(rgb16(c) for c in [(0, 0, 0)] * (HUD0 - 241) + cols + [(0, 0, 0)] * (15 - HUD0 + 241 - len(cols))))
        ports.append({**cmap, **{c: HUD0 + len(shared) + i for i, c in enumerate(own)}})

    def tile(px, cm=cmap):
        return cart(bytes(cm[tuple(c)] if c else 0 for c in px))
    longs = lambda xs: cart(struct.pack('>%dI' % len(xs), *xs))
    unit = [[tile(px) for px in h['kmh']], [tile(px) for px in h['mph']]]
    bonus = [(tile(px), x, y) for x, y, px in h['bonus'][:3]]  # the label; the value = ITEMT (hud.s item)
    # item icons (src/road.s HELD): black and shared colours as the rest, their own 2 colours in
    # CLUT ICON, ICON + 1 (rewritten every frame from ICOLS[item])
    # GB start countdown (tools/gbcount.py): black / white shared, grey / brown in ICON, ICON + 1
    # through item 0's colours (the "00" icon uses shared colours only; no item is held at the start)
    cd = json.load(open(os.path.join(ROOT, 'build', 'gbcount', 'count.json')))
    cdims = [Image.open(os.path.join(ROOT, 'build', 'gbcount', 'f%d.png' % i)) for i in range(len(cd['frames']))]
    cdown = sorted({c[:3] for im in cdims for c in im.getdata() if c[3]} - set(shared))
    assert len(cdown) <= 2, cdown
    icols, itiles = [], []
    for n, it in enumerate(h['items'] + [h['items'][0]] * (16 - len(h['items']))):
        own = sorted({tuple(c) for t in it for c in t if c} - set(shared))
        assert len(own) <= 2, (n, own)
        if n == 0:
            assert not own
            own = list(cdown)
        own += [(0, 0, 0)] * (2 - len(own))
        icols += own
        itiles += [tile(px, {**cmap, own[0]: ICON, own[1]: ICON + 1}) for px in it]
    slist, faces = [], []
    for r, por in enumerate(h['portrait']):
        for f in por:  # 6 tiles at x 14 + 8 (i % 3), y -1 + 16 (i // 3) (tools/gbhud.py asserts it)
            faces += [tile(px, ports[r]) for x, y, px in f]
        for u in range(2):
            recs = bonus + [(unit[u][0], 140, 32), (unit[u][1], 148, 32)]
            slist.append(cart(struct.pack('>H', len(recs)) + b''.join(struct.pack('>Ihh', *t) for t in recs)))
    posn, poss = [tile(px) for px in h['posn']], [tile(px) for px in h['poss']]
    first, last = [tile(px) for px in h['first']], [tile(px) for px in h['last']]
    postab = first + [t for n in range(2, 8) for t in (posn[n - 1], poss[7])] + last  # 1 .. 8
    # scaled bitmap, 48 rows: HEIGHT = rows - 1 (all of them here: the OP still shows the line where it
    # reaches 0, jagemu; not in VJ: a line of the bytes after the bitmap)
    p0 = (HB >> 3) << 43 | (STOP >> 3) << 24 | 47 << 14 | YPOS << 3 | 1
    p1 = XPOS | 3 << 12 | 1 << 15 | 20 << 18 | 20 << 28 | 1 << 47  # 8 bpp, 20 phrases, transparent
    p2 = HS | VS << 8 | VS << 16
    syms = dict(OBJ=cart(struct.pack('>QQQ', p0, p1, p2)), PALS=cart(pals), SLIST=longs(slist), FACES=longs(faces),
                POSTAB=longs(postab), NTAB=longs(posn), STAB=longs(poss), TENS=longs([tile(px) for px in h['tens']]),
                UNITS=longs([tile(px) for px in h['units']]), SPD=longs([tile(px) for px in h['speed']]),
                TTDIG=longs([tile(px) for px in h['ttdig']]), TTCOL=tile(h['colon'][0]),
                RINGTAB=longs([tile(px) for fr in h['ring'] for px in fr]),
                TSTART=cart(bytes(v for t in TSTART for v in t)), KMHK=cart(struct.pack('>2H', *KMHK)),
                ITEMT=longs(itiles), ICOLS=cart(struct.pack('>32H', *(rgb16(c) for c in icols))),
                **countdown(cd, cdims, {**cmap, **{c: ICON + i for i, c in enumerate(cdown)}}), **wipe(p1, p2),
                **bolt(cmap[(248, 248, 248)], p2), **places(cmap, p2))
    code = ramcode(asm('hud.s', RBASE=RBASE, **syms))
    race_start(m, code + 4)
    assert m[0xc268 - 0x8000:0xc26e - 0x8000] == bytes.fromhex('2c79000c1ae0')  # movea.l $c1ae0,a6
    put(m, 0xc268, struct.pack('>HI', 0x4ef9, code))  # jmp hud (it jumps back to $c26e)
    for a in (0x872e, 0x8738, 0x8742, 0x874c):  # the race's exit: move.w #0,$f00058 -> jsr bgx / nop
        assert m[a - 0x8000:a - 0x7ff8] == bytes.fromhex('33fc000000f00058'), hex(a)
        put(m, a, struct.pack('>HIH', 0x4eb9, code + 12, 0x4e71))
    assert m[0x8722 - 0x8000:0x872a - 0x8000] == bytes.fromhex('4a790000b24666f8')  # its wait: tst.w $b246 / bne.s
    put(m, 0x8722, struct.pack('>HIH', 0x4eb9, code + 8, 0x4e71))  # jsr wt
    for a in (0x8b14, 0x8d14, 0x8f64):  # the ISRs' move.l $c18ee,$f00020 -> jsr olp (no black frames at the start)
        assert m[a - 0x8000:a - 0x7ff6] == bytes.fromhex('23f9000c18ee00f00020'), hex(a)
        put(m, a, struct.pack('>HIHH', 0x4eb9, code + 16, 0x4e71, 0x4e71))
    g = GPU1[0] + 0xf03e74 - GPU1[1]
    assert m[g - 0x8000:g - 0x8000 + 6] == bytes.fromhex('9801d3fc0006')  # movei #$6d3fc,r1
    src = HB - 32
    ld = lambda n: 0xa5d4 if n == 0 else 0xac00 | n << 5 | 20  # load (r14[+n]),r20
    st = lambda n: 0xbdf4 if n == 0 else 0xc800 | n << 5 | 20  # store r20,(r15[+n])
    gpu = [0x980e, src & 0xffff, src >> 16, 0x894f] + [w for n in range(6) for w in (ld(n), st(n))] + [0xe400] * 2
    assert len(gpu) == 18  # 36 bytes: up to $f03e98 (movei #src,r14 / move r10,r15 / 6 x load, store / nop)
    put(m, g, struct.pack('>18H', *gpu))
    print('40_hud: %d shared colours, portraits +%s' % (len(shared), [len(p) - len(cmap) for p in ports]))
