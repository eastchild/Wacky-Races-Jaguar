"""One GB car per racer: the 8 racers (Burnout's 7 bikes + 1, 90_racers.py) drive GB cars 0-7 (player = 0).

Poses: Burnout's GPU picks a bike frame from 3 pose groups (pointers at $19eac, shared by all
bikes): pose list = 14 pose pointers (0 upright, 1-6 one side, 7 upright, 8-13 other side),
pose = 3 frames of (long data, word height, word width in phrases). src/gpupose.s makes the
groups per racer: 3 tables of 8 pointers right below a relocated copy of the sprite descriptor
list $23f9c (the list the GPU walks with r13 = list + 4 * racer).
Animations: a racer's field +$30 points to a sequence of 16-byte steps (frame A = the rider,
frame B = the bike; data -1 = none / normal pose, 0 = nothing) in $1a308-$1a8e8, shared by all
racers. Each racer gets its own copy (racer 0: the original); the 68000 sites that start a
sequence call a stub that adds the racer's copy base. Crashes: rider frames -> an empty frame, the car spins through
its steering poses. Start/finish: the car upright.
GB explosion (Burnout's crash $d4b6: our bombs, parked vehicles, pyramids, lava, the player's
projectiles): instead of the spin, the car's GB crash sequence (cart): the steps of GB 01:562f (one
per 8 frames, as Burnout's +$68 / 16 at +2 a frame): explosion, wreck, then HIDE steps of nothing
(GB C1FF = $80: the car put back mid-road); xcrash (src/carpal.s) sets it and its timer. The
explosion's 3 colours are not the car's: xclut puts them in the racer's CLUT entries 1-3 during
those steps.
GB opponent hit (projectile, lightning: C518 1..$7e, 01:5b56; road.s zap): the dust cloud then the
car's wreck (its explosion's last step), HCLOUD + HWRECK steps (hcrash); the cloud's colours by xclut
as the explosion's (tools/gbitems.py: one cloud image, the GB's largest; the 2 frames of C518 1-2 skipped).
GB W shield (item 11): the player's car colours cycle to blue: xclut puts WPC[car][C1F4 & 15]
(tools/gbitems.py w.json, in this car's colour order) in its CLUT entries 1-3.
Frames: GB poses enlarged x2, 4 bpp, colours 1-3 = the car's colours (CLUT block per racer,
written by src/carpal.s). Everything lives in the old bike/rider graphics ($252d0-$48538),
static module data no longer used. Out of RAM there (and $6ef60-$a38e0 is a race work buffer,
$1a9000+ follows the music samples), the GB steering level 2 is dropped.
Racer choice: the GB car chosen in the menu ($214e, 0-7) = the player's car; carpal deals the cars
to the 8 racers at race start from per-car tables (racer k car k; the racer that had the player's
car gets car 0)."""
import json, math, os, struct
from PIL import Image

RACE = 0x99e4b0
MENU = 0x994e08  # title/menus module (bike select: $204e = player 1's choice, 0-6)
GPU1 = (0x12100, 0xf03000)  # 1-player GPU program: module address, GPU address
DESC, DESC_END = 0x23f9c, 0x24118  # sprite descriptor pointer list (ends with -1)
SEQ, SEQ_END = 0x1a308, 0x1a8e8  # animation sequences
CRASH = [0x1a308, 0x1a3e8, 0x1a498, 0x1a5b8, 0x1a648]  # crash sequence starts (+ end)
AREA = (0x252d0, 0x482f8)  # old bike and rider frames (their last $240 bytes: src/ram.inc RGHX, RMV)
SPARE = 128  # descriptor list entries left free (-1) for the GB roadside objects (20_tracks.py)
CARS = 8  # GB cars 0-7 (= RACERS, 90_racers.py)
LEVEL = [1, 1, 3, 3, 4, 4]  # Burnout lean poses 1-6 -> GB steering levels kept (1, 3, 4)
SPIN = ['l4', 'l3', 'c0', 'r3', 'r4', 'r3', 'c0', 'l3']  # crash: the car spins
HIDE = 44  # GB frames hidden after the explosion's steps (C1FF = $80 until 0, measured: tools/gbcar.py)
HCLOUD, HWRECK = 3, 13  # GB C518 3..$17 (21 frames), $18..$7e (103 frames): 8-frame steps
XSITE, XTIMER = 0xd4d6, 0xd4e6  # $d4b6's move.l #$1a308,$30(a0) / move.w #$e1,$6e(a0)
# 68000 `move.l #sequence,$30(aN)` / `cmpi.l #sequence,$30(aN)` sites (8 bytes): address -> register
SITES = {0x912a: 'a0', 0x9156: 'a0', 0x95d2: 'a0', 0x9610: 'a0', 0x9a50: 'a0', 0xb95c: 'a1', 0xb97a: 'a1', 0xb9c4: 'a0', 0xb9e4: 'a0', 0xd296: 'a1',
         0xd2b4: 'a1', 0xd30c: 'a0', 0xd32a: 'a0', 0xd4d6: 'a0', 0xd528: 'a0', 0xd566: 'a0',
         0xd5ae: 'a0'}


def rgb16(c):  # VARMOD RGB pixel: R5 B5 G5 1
    r, g, b = c[0] >> 3, c[1] >> 3, c[2] >> 3
    return (r << 11) | (b << 6) | (g << 1) | 1


WP = 3  # every car frame is 3 phrases of 2 bpp = 96 px wide (the GB cars are <= 40 px, x2 = 80)


def frame2(im, cols):
    """GB image -> x2 2 bpp bitmap (colours 1-3 + transparent: half the 4 bpp size), centred in WP
    phrases (one width for all: the GPU's x offset (lean table, below) is -half of it). Returns
    (data, height, width in phrases)."""
    im = im.resize((im.size[0] * 2, im.size[1] * 2), Image.NEAREST)
    w, h = im.size
    assert w <= WP * 32, w
    x0 = (WP * 32 - w) // 2
    px = im.load()
    out = bytearray(WP * 8 * h)
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3]:
                v = cols.index(p[:3]) + 1
                o = y * WP * 8 + (x + x0) // 4
                out[o] |= v << 2 * (3 - (x + x0) % 4)
    return bytes(out), h, WP


def L(m, a):
    return struct.unpack('>I', m[a - 0x8000:a - 0x7ffc])[0]


def apply(mods):
    m = mods[RACE]
    seqs = bytes(m[SEQ - 0x8000:SEQ_END - 0x8000])
    cars = []
    for r in range(CARS):
        d = os.path.join(ROOT, 'build', 'car%s' % (r or ''))
        ims = {n: Image.open(os.path.join(d, n + '.png')).convert('RGBA')
               for n in ('c0a', 'c0b', 'l1', 'l3', 'l4', 'l4b', 'r1', 'r3', 'r4', 'r4b', 'b1', 'b2')}
        cols = sorted({c[:3] for im in ims.values() for n, c in im.getcolors() if c[3]})
        assert len(cols) <= 3, (r, cols)
        cols += [(0, 0, 0)] * (3 - len(cols))
        xs, k = [], 1
        while os.path.exists(os.path.join(d, 'x%02d.png' % k)):
            xs.append(Image.open(os.path.join(d, 'x%02d.png' % k)).convert('RGBA'))
            k += 1
        cars.append(({n: frame2(im, cols) for n, im in ims.items()}, cols, xs))
    # the explosion's colours: car 0's first step; its steps come first for every car, then the wreck
    # (the car's colours)
    xcol = sorted({c[:3] for n, c in cars[0][2][0].getcolors() if c[3]})
    xst = None
    for r, (_, cols, xs) in enumerate(cars):
        kind = [{c[:3] for n, c in im.getcolors() if c[3]} <= set(xcol) for im in xs]
        n = kind.index(False)
        assert len(xs) >= 9 and not any(kind[n:]) and all({c[:3] for n_, c in im.getcolors() if c[3]} <= set(cols) for im in xs[n:]), r
        assert xst in (None, n), (r, n)
        xst = n
    xcol += [(0, 0, 0)] * (3 - len(xcol))
    gi = os.path.join(ROOT, 'build', 'gbitems')
    cloud = Image.open(os.path.join(gi, 'cloud.png')).convert('RGBA')
    ccol = sorted({c[:3] for n, c in cloud.getcolors() if c[3]})
    assert len(ccol) == 3, ccol
    wj = json.load(open(os.path.join(gi, 'w.json')))
    assert RACERS == CARS
    at = [AREA[0]]

    def alloc(n):
        a = at[0]
        at[0] = (a + n + 7) & ~7
        assert at[0] <= AREA[1], '10_cars: out of room'
        return a
    code_at, cols_at, bases_at = alloc(0x500), alloc(6 * CARS), alloc(32)
    lists_at, seqb_at = alloc(4 * CARS), alloc(4 * CARS)  # per car, read by carpal
    xsc_at, xlc_at = alloc(4 * CARS), alloc(2 * CARS)  # per car: GB crash sequence, timer (carpal)
    xseqs_at, xlens_at, xcl_at, xon_at = alloc(32), alloc(16), alloc(64), alloc(8)  # per racer (xcrash, xclut)
    put(m, xon_at, bytes(8))  # (carpal clears it too) no CLUT write before carpal has run
    hsc_at, hseqs_at, wpc_at, xw_at = alloc(4 * CARS), alloc(32), alloc(4 * CARS), alloc(4)  # hcrash, W (xclut)
    blists_at, plv_at = alloc(4 * CARS), alloc(8)  # per car: tilted lists; the player's lists (pbpose)
    blists = []
    xframes, xseqs, xlens, hseqs, wpcs = {}, [], [], [], []
    # empty frame (1 phrase, transparent): the rider; its OP objects keep the IWIDTH of their
    # template (11 phrases seen; the GPU writes DWIDTH): the OP read the next table's bytes on its
    # row (a dotted line beside a crashing racer): 16 phrases of zeros
    b0 = alloc(128)
    put(m, b0, bytes(128))
    blank = struct.pack('>IHH', b0, 1, 1)
    newt = alloc(96 + DESC_END - DESC + 4 * SPARE)
    # frames + per-racer pose lists and sequence copies
    lists, bases = [0] * CARS, [0] * CARS
    for r in range(CARS):
        fr, cols, _ = cars[r]
        ent = {}
        for n, (data, h, wp) in fr.items():
            if n[0] == 'b':
                a = cart(data)  # (the tilted ones: the GPU reads them in the cart)
            else:
                a = alloc(len(data))
                put(m, a, data)
            ent[n] = struct.pack('>IHH', a, h, wp)
        ent['c0'] = ent['c0a']
        # pose = 3 frames chosen by the GPU (|steering| - 3 x distance: all the same here); the
        # wheels turn as on the GB: pose group A (c0a, l4, r4) and B (c0b, l4b, r4b), picked by
        # the racer's distance (src/gpupose.s); levels 1 and 3 are transients on the GB (one frame)
        poses = {'c0': ent['c0a'] * 3, 'c0B': ent['c0b'] * 3, 'b1': ent['b1'] * 3, 'b2': ent['b2'] * 3}
        for s in 'lr':
            for k in (1, 3, 4):
                poses[s + str(k)] = ent[s + str(k)] * 3
            poses[s + '4B'] = ent[s + '4b'] * 3
        addr = {}
        for n, p in poses.items():
            addr[n] = alloc(len(p))
            put(m, addr[n], p)
        lst = [addr['c0']] + [addr['l%d' % k] for k in LEVEL] + [addr['c0']] + [addr['r%d' % k] for k in LEVEL]
        lstb = [addr['c0B']] + [addr['l4B' if k == 4 else 'l%d' % k] for k in LEVEL] + [addr['c0B']] +                [addr['r4B' if k == 4 else 'r%d' % k] for k in LEVEL]
        lists[r] = alloc(112)  # group A's list, then group B's (carpal: LISTS[c] + 56)
        put(m, lists[r], struct.pack('>28I', *(lst + lstb)))
        # bounce off a rival (GB 01:62f6 steps 1-6, road.s PB): the car tilted whatever the steering;
        # PB 1 = GB C526 $81 (sprite byte 1: b2), then PB -1 = $01 (byte 0: b1)
        blists.append(alloc(112))
        put(m, blists[-1], struct.pack('>28I', *[addr['b2']] * 14 + [addr['b1']] * 14))
        # this racer's animation sequences
        sq = bytearray(seqs)
        for o in range(0, len(sq), 16):
            a = SEQ + o
            for slot in (0, 8):
                v = struct.unpack('>I', sq[o + slot:o + slot + 4])[0]
                if not 0x24000 <= v < 0x50000:
                    continue  # -1 / 0 markers
                if slot == 0 and a < CRASH[-1]:
                    sq[o:o + 8] = blank  # crash: no rider (-1 would change the 68000's logic)
                elif slot == 8 and a < CRASH[-1]:
                    s0 = max(c for c in CRASH if c <= a)
                    sq[o + 8:o + 16] = ent[SPIN[((a - s0) // 16) % len(SPIN)]]
                else:  # start/finish: A = whole rider + bike image (B is -1 there), only A is drawn;
                    # the wheels turn step by step (the start sequence plays for seconds while
                    # the car pulls away; out of it, gpupose.s alternates them by distance)
                    sq[o + slot:o + slot + 8] = ent['c0b' if o // 16 % 2 else 'c0a']
        b = SEQ if r == 0 else alloc(len(sq))
        put(m, b, bytes(sq))
        bases[r] = b
        # its GB crash sequence (cart, read by the GPU): A = no rider, B = the step's image
        xs = cars[r][2]
        xq = b''
        for k, im in enumerate(xs):
            f = frame2(im, xcol if k < xst else cols)
            if f[0] not in xframes:
                xframes[f[0]] = cart(f[0])
            xq += blank + struct.pack('>IHH', xframes[f[0]], f[1], f[2])
        xq += blank * 2 * -(-HIDE // 8)
        xseqs.append(cart(xq))
        xlens.append(2 * (8 * len(xs) + HIDE) + 3)  # Burnout ends it at +$68 (1, +2 a frame) + 2 >= +$6e
        # its GB hit sequence: cloud, then wreck
        hq = b''
        for f in [frame2(cloud, ccol)] * HCLOUD + [frame2(xs[-1], cols)] * HWRECK:
            if f[0] not in xframes:
                xframes[f[0]] = cart(f[0])
            hq += blank + struct.pack('>IHH', xframes[f[0]], f[1], f[2])
        # the GPU draws step HCLOUD + HWRECK for a frame before Burnout ends the sequence (HLEN): a guard
        # step (the wreck again); the next cart blob there gave odd data / huge widths, which stay OR-ed
        # into the racer's OP template (LINK and IWIDTH: HUD and player gone, cars doubled until the end)
        hq += hq[-16:]
        hseqs.append(cart(hq))
        # its W shield colours (GB palette entries -> this car's colour order)
        own = [tuple(c) for c in wj[r]['own']]
        assert set(cols) <= set(own) | {(0, 0, 0)}, (r, cols, own)
        wpcs.append(cart(b''.join(struct.pack('>3H', *(rgb16(tuple(w[own.index(c)])) if c in own else rgb16(c) for c in cols))
                                  for w in wj[r]['w'])))
    # per-racer pose groups (g2, g1, g0: the GPU subtracts 32 per group; g0 = list A, g1 = list B,
    # g2 unused; carpal rewrites them at race start) + relocated descriptor list
    groups = lists
    put(m, newt, struct.pack('>8I', *groups) + struct.pack('>8I', *(g + 56 for g in groups)) + struct.pack('>8I', *groups))
    # the racers' descriptors (list entries 0-31: bike k, rider k + 8 (GPU sequence path $f03678:
    # r13 + 32), ...; all blank, filled per frame): 2 bpp (word +10 = OP depth, copied by $89ee into
    # their OP templates at race start; CLUT index = the racer's block + pixel as in 4 bpp)
    for i in range(32):
        d = L(m, DESC + 4 * i)
        assert m[d + 10 - 0x8000:d + 12 - 0x8000] == bytes([0, 2]) and L(m, d + 4) == 0x24e30, i
        put(m, d + 10, bytes([0, 1]))
    put(m, newt + 96, m[DESC - 0x8000:DESC_END - 0x8000] + bytes.fromhex('ff') * 4 * SPARE)
    for a in (0x8568, 0xbdd8):  # 68000: lea $23f9c,aN
        assert L(m, a) == DESC
        put(m, a, struct.pack('>I', newt + 96))
    for g in (0xf03408, 0xf039aa, 0xf03b76):  # GPU: movei #$23f9c,rN (immediate word-swapped)
        a = GPU1[0] + g - GPU1[1] + 2
        assert m[a - 0x8000:a - 0x7ffc] == struct.pack('>HH', DESC & 0xffff, DESC >> 16)
        put(m, a, struct.pack('>HH', (newt + 96) & 0xffff, (newt + 96) >> 16))
    gp = asm('gpupose.s')
    assert len(gp) == 32
    put(m, GPU1[0] + 0xf03486 - GPU1[1], gp)
    # Burnout's bike leans: half of the pose list = sign(x - camera x) XOR sign(steering), the OP
    # mirrors the frame (r1, sprite flag) by the steering sign (by the side when upright). The GB
    # car has its own left and right poses: half = steering sign only (>= 0 = left: entries 0-6 =
    # l poses), never mirrored.
    for a, old, new in ((0xf034a8, '2c02', '2842'),   # xor r0,r2 -> or r2,r2
                        (0xf0344e, '0821', 'e400'),   # addq #1,r1 -> nop
                        (0xf03480, '8c21', '8c01')):  # moveq #1,r1 -> moveq #0,r1
        o = GPU1[0] + a - GPU1[1]
        assert m[o - 0x8000:o - 0x7ffe].hex() == old, hex(a)
        put(m, o, bytes.fromhex(new))
    # Guard: the 3 template writers (pose path, sequence rider / bike) did template = (old & $7ff) |
    # data << 8, then OR-ed w (r0) into its DWIDTH word: one bad (data, h, w) triple (odd data, w >= 1024)
    # stayed in the template's LINK / IWIDTH until the race's end (no player car or HUD, doubled cars).
    # Now template = (data & ~7) << 8 (a template's LINK is 0: the GPU adds the list's) and w & $3ff.
    guard = bytes.fromhex('6462' '62a2' 'bde2' '6140' '66c0' 'e400')  # shrq #3,r2 / shlq #11,r2 /
    for a, old in ((0xf0358e, 'a5f26302617266b22852bdf2'),          # store r2,(r15) / shlq #22,r0 /
                   (0xf03698, 'a5f26172630266b22852bdf2'),          # shrq #22,r0 / nop
                   (0xf03726, 'a5f26172630266b22852bdf2')):
        o = GPU1[0] + a - GPU1[1]
        assert m[o - 0x8000:o - 0x7ff4].hex() == old, hex(a)
        put(m, o, guard)
    # Sprite x: racer x + r6 = the bitmap's LEFT edge (racer units: 1.25 per bitmap px). Burnout's r6
    # (lean table $6dc70: 2 x 7 (x, y) words by |steering| / 4; upright: +22 / -22 by side, GPU
    # $f0347c / $f03484) is +-half a bike, + for the mirrored frames (XPOS = right edge). Never
    # mirrored, the cars were drawn 22 + half a car right of their place (~50 px at the car's line:
    # the projectile left of the car, road.s had measured it as MCAR). Now -half the car's bitmap
    # (WP phrases of 2 bpp = 96 px for every frame: -60)
    for a, old in ((0xf0347c, '8ec6'), (0xf03484, '2006')):  # moveq #22,r6 / neg r6 -> nop: the table's
        o = GPU1[0] + a - GPU1[1]
        assert m[o - 0x8000:o - 0x7ffe].hex() == old, hex(a)
        put(m, o, bytes.fromhex('e400'))
    lean = struct.unpack('>28h', m[0x6dc70 - 0x8000:0x6dc70 - 0x8000 + 56])
    assert lean[:2] == (-22, 42) and lean[14:16] == (22, 42)
    half = WP * 32 * 5 // 8  # half the bitmap in racer units: 96 px x 1.25 / 2 = 60
    put(m, 0x6dc70, struct.pack('>28h', *(v if i % 2 else -half for i, v in enumerate(lean))))
    # cars by number (carpal deals them to the racers at race start: the player picks one)
    put(m, lists_at, struct.pack('>%dI' % CARS, *lists))
    put(m, seqb_at, struct.pack('>%dI' % CARS, *bases))
    # sequence starts: per-racer copies (fixed racers: 0 at $6ba3c, 1 at $6bae0, set by carpal)
    put(m, bases_at, struct.pack('>8I', *bases))
    put(m, xsc_at, struct.pack('>%dI' % CARS, *xseqs))
    put(m, xlc_at, struct.pack('>%dH' % CARS, *xlens))
    put(m, hsc_at, struct.pack('>%dI' % CARS, *hseqs))
    put(m, wpc_at, struct.pack('>%dI' % CARS, *wpcs))
    put(m, blists_at, struct.pack('>%dI' % CARS, *blists))
    defs = dict(CODE=code_at, COLS=cols_at, BASES=bases_at, LISTS=lists_at, SEQB=seqb_at, GROUPS=newt, N=RACERS, RBASE=RBASE,
                NC=CARS, XSC=xsc_at, XLC=xlc_at, XSEQS=xseqs_at, XLENS=xlens_at, XCL=xcl_at, XON=xon_at, XST=xst,
                XCOL=cart(struct.pack('>3H', *map(rgb16, xcol))), HSC=hsc_at, HSEQS=hseqs_at, HST=HCLOUD,
                HLEN=2 * 8 * (HCLOUD + HWRECK) + 3, CCOL=cart(struct.pack('>3H', *map(rgb16, ccol))), WPC=wpc_at, XW=xw_at,
                BLISTS=blists_at, PLV=plv_at)
    # Burnout's top-speed tuck ($95d2: straight, speed >= $a40 -> sequence $1a6c8 held on its first
    # step): its one image froze the GB car's wheels (user 2026-12-19); the GB car has no tuck: never
    # started (tst.w $6e(a0) -> bra $9618)
    assert m[0x95e2 - 0x8000:0x95e8 - 0x8000].hex() == '4a68006e6630'
    put(m, 0x95e2, bytes.fromhex('60000034'))
    # $d4b6: the stub sets +$30 and +$6e (xcrash); its own timer write after it goes
    assert m[XTIMER - 0x8000:XTIMER - 0x7ffa].hex() == '317c00e1006e'
    put(m, XTIMER, bytes.fromhex('4e71') * 3)
    for i, (a, k) in enumerate(((0xa482, 0), (0xa6b6, 0), (0xaa3c, 1), (0xac70, 1))):  # move.l #seq,$6ba3c/$6bae0
        v = L(m, a + 2)
        assert m[a - 0x8000:a - 0x7ffe] == b'\x23\xfc' and SEQ <= v < SEQ_END
        defs.update({'FA%d' % i: a + 2, 'FK%d' % i: k, 'FO%d' % i: v - SEQ})
    stubs = []
    for a, reg in sorted(SITES.items()):
        op, v, disp = struct.unpack('>HIH', m[a - 0x8000:a - 0x7ff8])
        n = int(reg[1])
        assert op in (0x217c | n << 9, 0x0ca8 | n) and disp == 0x30 and SEQ <= v < SEQ_END, hex(a)
        stubs.append((a, reg, v, op & 0xff00 == 0x0c00))
    src = open(os.path.join(ROOT, 'src', 'carpal.s')).read() + '\n'
    for a, reg, v, cmp in stubs:  # 24 bytes each; the compare only feeds beq/bne (Z is symmetric)
        if a == XSITE:
            assert v == CRASH[0] and reg == 'a0' and not cmp
            src += 's_%x:\tmove.l\td0,-(a7)\n\tmove.l\ta0,d0\n\tbsr.w\txcrash\n\tmove.l\t(a7)+,d0\n\trts\n' % a
            src += '\tnop\n' * 6
            continue
        src += 's_%x:\tmove.l\td0,-(a7)\n\tmove.l\t%s,d0\n\tbsr.w\tseqbase\n\tadd.l\t#$%x,d0\n' % (a, reg, v - SEQ)
        src += ('\tcmp.l\t$30(%s),d0\n\tmovem.l\t(a7)+,d0\n\trts\n' if cmp else
                '\tmove.l\td0,$30(%s)\n\tmove.l\t(a7)+,d0\n\trts\n\tnop\n') % reg
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    gen = os.path.join(ROOT, 'build', 'cars.s')
    open(gen, 'w').write(src)
    code = asm(gen, **defs)
    assert len(code) <= 0x500, len(code)
    put(m, code_at, code)
    cols_all = [rgb16(c) for _, cols, _ in cars for c in cols]
    put(m, cols_at, struct.pack('>%dH' % len(cols_all), *cols_all))
    put(m, 0x10612, struct.pack('>HI', 0x4eb9, code_at))  # jsr carpal (was lea $bae72,a0)
    # stub addresses: assemble order = carpal, seqbase, then one stub per site (24 bytes each)
    stub0 = code_at + len(code) - 24 * len(stubs)
    for i, (a, reg, v, cmp) in enumerate(stubs):
        s = stub0 + 24 * i
        assert code[s - code_at + 2:s - code_at + 4] == bytes.fromhex({'a0': '2008', 'a1': '2009'}[reg])
        put(m, a, struct.pack('>HIH', 0x4eb9, s, 0x4e71))  # jsr s_xxx ; nop
    # bike/racer select (title module): all 7 choices, not 6 (the 7th was a cheat, flag $20e0)
    menu = mods[MENU]
    assert menu[0xaf38 - 0x8000:0xaf3a - 0x8000] == b'\x66\x00'  # tst.w $20e0.w ; bne.w 7 choices
    menu[0xaf38 - 0x8000] = 0x60  # -> bra.w
    print('10_cars: %d racers, %d bytes free in the old bike area' % (RACERS, AREA[1] - at[0]))
