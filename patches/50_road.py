"""GB on-road objects' contacts with the player and the GB items (roulette, fire, effects: src/road.s). 20_tracks.py draws the objects and
writes build/road.json (objects file address, blank type, per slot: entry, kind, GB x,
half-width, offset in the objects file, type; missile entry offset and types). road.s is chained before hud.s at $c268 (every
race frame). Item tables: GB 01:55af (16 items per GB racer id, read by the roulette)."""
import json, os, struct

RACE = 0x99e4b0
XCLUT = 0x252d0 + 4  # 10_cars.py's area start (its code) + 4: bra.w xclut (src/carpal.s)
HCRASH = 0x252d0 + 8  # + 8: bra.w hcrash
PBPOSE = 0x252d0 + 12  # + 12: bra.w pbpose
FIRECOL = 0x81fe  # fire = A (pad column $f14000, bit 1 active low); B accelerates, C brakes (user 2026-12-13)
import gbrace
GBROM = gbrace.ROM


def finish(m):
    """GB end of race instead of Burnout's (user 2026-12-12): Burnout's 1P line crossing ($9740) let the
    camera brake to a halt (+$5e = 3) while the bike rode on (along an autopilot path; in TIME TRIAL
    sped up to $c80) and left the race $b4 frames later. GB (PyBoy, gb_prefinish): the camera follows
    the car, which slows down straight ahead to a stop (road.s rules), then the wipe and the exit."""
    # the race ISR's line crossing $9740 and the TIME TRIAL ISR's copy of it $98c4
    for a in (0x979c, 0x9920):  # tst.w +$5e / bne.s: no camera stop
        assert m[a - 0x8000:a - 0x7ffe] == bytes.fromhex('6612'), hex(a)
        put(m, a, bytes.fromhex('6012'))  # bra.s
    for a in (0x9772, 0x97ba, 0x98f6, 0x993e):  # move.w #$b4,$c1b18 (the finish wait, $86e2) -> endless: road.s ends it
        assert m[a - 0x8000:a - 0x7ff8] == bytes.fromhex('33fc00b4000c1b18'), hex(a)
        put(m, a + 2, struct.pack('>H', 0x7fff))
    # TIME TRIAL ISR after the line: $c1b2c (the speed at the line) += 1/32 up to $c80, written to the
    # speed at $90fa -> never sped up (cmp.l #$c80 / bge.s -> bra.s): road.s writes $c1b2c
    assert m[0x90e6 - 0x8000:0x90ee - 0x8000] == bytes.fromhex('b0bc00000c806c0c')
    put(m, 0x90ec, bytes.fromhex('600c'))


def apply(mods):
    m = mods[RACE]
    r = json.load(open(os.path.join(ROOT, 'build', 'road.json')))
    tabs = [cart(b''.join(struct.pack('>HBbHBB', e, kd, gx, off, t, half) for e, kd, gx, half, off, t in sorted(rs))
                 + bytes.fromhex('ffff')) for rs in r['roads']]
    # each table's end mark (road.s: the finish banner = the entry before it, the search before the line)
    ends = [t + 8 * len(rs) for t, rs in zip(tabs, r['roads'])]
    gb = open(GBROM, 'rb').read()
    items = gb[0x55af:0x55af + 128]  # bank 1
    # GB special surfaces (road.s surf): per course the location's type, then (first, end) entries
    surfs = [cart(struct.pack('>H', t) + b''.join(struct.pack('>HH', a, b) for a, b in brs) + bytes.fromhex('ffff'))
             for t, brs in r['surf']]
    # GB jump profiles (01:651c: one signed byte per frame = the car sprite's y, $80 ends): small hop
    # (speed < $140), jump, the GB racer id 2's long glide
    prof = lambda a: gb[a:gb.index(0x80, a) + 1]
    jumps = cart(prof(0x6534) + prof(0x6546) + prof(0x6598))
    # New York / Michigan road shading by distance (20_tracks.py DEPTHJ, road.s shade): per course 0 or a blob
    depths = []  # road.s shade: every row ready to copy
    for d in r['depth']:
        if d:
            p, n, base, nh, gnd = d
            jn = len(base)
            d = cart(struct.pack('>4H%dH' % (p * jn + len(gnd)), p, n, jn, nh, *(b + (q + i) % p for q in range(p) for i, b in enumerate(base)),
                                 *(gnd[64 * i + (q + i & 63)] for q in range(64) for i in range(2 * jn))))
        depths.append(d)
    j1, j2 = len(prof(0x6534)), len(prof(0x6534)) + len(prof(0x6546))
    # the racers' sprite descriptors (GPU 1P movei at $f03408, 10_cars' relocated list: racer k = entry k)
    o = 0x12100 + 0xf03408 - 0xf03000 + 2
    lo, hi = struct.unpack('>HH', m[o - 0x8000:o - 0x7ffc])
    # GPU $f03570 storew r2,(r15): descriptor +0 (the sprite's height above the road) = word at racer
    # +$34; the 68000 resets +$34 within the frame, so road.s now writes +0 itself (the jump added)
    o = 0x12100 + 0xf03570 - 0xf03000
    assert m[o - 0x8000:o - 0x7ffe].hex() == 'b9e2', m[o - 0x8000:o - 0x7ffe].hex()
    put(m, o, bytes.fromhex('e400'))  # nop
    assert m[0xc268 - 0x8000:0xc26a - 0x8000] == bytes.fromhex('4ef9')  # jmp hud (40_hud.py)
    nxt = struct.unpack('>I', m[0xc26a - 0x8000:0xc26e - 0x8000])[0]
    for a in (XCLUT, HCRASH, PBPOSE):  # bra.w xclut / hcrash / pbpose (10_cars.py)
        assert m[a - 0x8000:a - 0x7ffe].hex() == '6000', hex(a)
    # the engine's GB speed (road.s engsp): per GB racer id, its 01:4731 struct's max on the flat, brake and
    # acceleration by surface (words +0, +6..+10, +12..+16)
    engt = b''
    for i in range(8):
        p = struct.unpack('<H', gb[0x4731 + 2 * i:0x4733 + 2 * i])[0]
        w = struct.unpack('<9h', gb[p:p + 18])
        assert 460 <= w[0] <= 520 and all(v < 0 for v in w[3:6]) and all(v > 0 for v in w[6:9]), (i, w)
        engt += struct.pack('>7h', w[0], *w[3:9])
    bolts = gb[0x469a:0x469a + 120]  # bank 1: the lightning's bolt by C1FB 0-119 (01:4555 reads 01:4698 + C1FB + 2)
    # the GB opponents' convoy per course (tools/gbpack.py; road.s pack): index slot + 9 x set (20_tracks.py
    # SETS), 0 = none (TIME TRIAL). +6 = the last step of segment CB54 / 4 (GB C1D7 - $cc00 <= CB54)
    gp = json.load(open(os.path.join(ROOT, 'build', 'gbpack.json')))
    packs = [0] * 9
    for s in ('arcade', 'endurance', 'championship'):
        for c in gp[s]:
            o = bytes(c['order'])
            packs.append(cart(struct.pack('>6H', c['gap'], c['ahead'], c['behind'], (c['cb54'] // 4 + 1) * 120 - 1, c['start'],
                                          12 + len(o)) + o + struct.pack('>%dH' % len(c['list']), *c['list'])))
    assert m[0x9c9c - 0x8000:0x9ca2 - 0x8000] == bytes.fromhex('48e770202602') and m[0x9cbc - 0x8000:0x9cbe - 0x8000] == bytes.fromhex('d6bc')
    late = ramcode(asm('late.s', TRKB=struct.unpack('>I', m[0x9cbe - 0x8000:0x9cc2 - 0x8000])[0]))  # frames over 1/60 s: below
    put(m, 0x9c9c, struct.pack('>HI', 0x4ef9, late + 28))
    code = ramcode(asm('road.s', GSTOP=late + 16, RBASE=RBASE, ROADS=cart(struct.pack('>%dI' % len(tabs), *tabs)), ROADE=cart(struct.pack('>%dI' % len(ends), *ends)), ITEMS=cart(items), OBJS=r['objs'],
                    BLANK=r['blank'], EDGE8=r['edge'] >> 8, NEXT=nxt,
                    MISST=cart(bytes(t for ts in r['miss'] for t in ts)), FIRECOL=FIRECOL, MXOFF=cart(struct.pack('>%dh' % len(r['mxoff']), *r['mxoff'])), CAR=r['car'],
                    SURFS=cart(struct.pack('>%dI' % len(surfs), *surfs)), JUMPS=jumps, J1=j1, J2=j2, DLIST=hi << 16 | lo, XCLUT=XCLUT,
                    HCRASH=HCRASH, PBPOSE=PBPOSE, ENGT=cart(engt), BOLTT=cart(bolts), PACKS=cart(struct.pack('>36I', *packs)),
                    DEPTHS=cart(struct.pack('>%dI' % len(depths), *depths)), TRACK=r['track'], GROUNDRAM=r['groundram']))
    put(m, 0xc26a, struct.pack('>I', code))
    # road.s mdraw (code + 4) moves the missile entry while the GPU is idle: the VBlank ISR starts the
    # GPU ($8b3c) then runs road ($c268) while the GPU walks the objects file (the flag waited for at
    # $8ba8 is set before that walk). The ISR's `move.l #$4080,$f02100` (before the GPU restart) ->
    # jsr mdraw (which does it: GSTOP) / nop / nop
    assert m[0x8b1e - 0x8000:0x8b28 - 0x8000] == bytes.fromhex('23fc0000408000f02100')
    put(m, 0x8b1e, struct.pack('>HIHH', 0x4eb9, code + 4, 0x4e71, 0x4e71))
    # frames over 1/60 s (src/late.s): the ISRs' waits for the GPU flags (each tested twice), the 2P one's stop
    # of the GPU (1P, TIME TRIAL: mdraw) and their ends (1P, 2P, TIME TRIAL)
    for w, flag, n in ((0x8ba8, 0xc1b3c, 0), (0x9002, 0xc1b3c, 0), (0x9f12, 0xc1af0, 1), (0x9f2e, 0xc1af4, 2), (0x9f76, 0xc1aec, 3)):
        test = m[w - 0x8000:w - 0x7ffe] + struct.pack('>I', flag)  # tst.l flag / move.l flag,d0; beq.s
        assert m[w - 0x8000:w - 0x7ff0] == test + bytes.fromhex('67f8') + test + bytes.fromhex('67f0'), hex(w)
        put(m, w, struct.pack('>HI', 0x4eb9, late + 4 * n) + bytes.fromhex('4e71') * 5)
    assert m[0x8d1e - 0x8000:0x8d28 - 0x8000] == bytes.fromhex('23fc0000408000f02100')
    put(m, 0x8d1e, struct.pack('>HIHH', 0x4eb9, late + 16, 0x4e71, 0x4e71))
    for w in (0x8cb2, 0x8f48, 0x9124):
        assert m[w - 0x8000:w - 0x7ffa] == bytes.fromhex('4cdf7fff4e73'), hex(w)
        put(m, w, struct.pack('>HI', 0x4ef9, late + 20))
    # TIME TRIAL (Burnout mode 3, alone): its VBlank ISR ($8f60, from $18fe8[3]) ran Burnout's TIME
    # TRIAL HUD ($ccd4) instead of $c268: road.s / hud.s never ran, the GB countdown waited forever (race
    # stuck before the start, no HUD). Now $c268 as the race ISR ($8b10), and the same mdraw hook.
    assert m[0x8f6e - 0x8000:0x8f78 - 0x8000] == bytes.fromhex('23fc0000408000f02100')
    put(m, 0x8f6e, struct.pack('>HIHH', 0x4eb9, code + 4, 0x4e71, 0x4e71))
    assert m[0x8fda - 0x8000:0x8fde - 0x8000] == bytes.fromhex('61003cf8')  # bsr.w $ccd4
    put(m, 0x8fda, struct.pack('>Hh', 0x6100, 0xc268 - 0x8fdc))  # bsr.w $c268
    # A = fire, C = brake (user 2026-12-13: A and C swapped): Burnout's pad routine reads A (column
    # $81fe) for $2054 bits 0-1 (brake) and C ($81fb) for bits 4-5 (a function): columns swapped,
    # and the second read (now A) gives nothing (st.b (a0,d6.w) nopped; road.s reads A to fire)
    assert m[0xa2a6 - 0x8000:0xa2aa - 0x8000] == bytes.fromhex('33fc81fe') and m[0xa2e0 - 0x8000:0xa2e4 - 0x8000] == bytes.fromhex('33fc81fb')
    assert m[0xa2fa - 0x8000:0xa2fe - 0x8000] == bytes.fromhex('50f06000')
    put(m, 0xa2a8, bytes.fromhex('81fb'))
    put(m, 0xa2e2, bytes.fromhex('81fe'))
    put(m, 0xa2fa, bytes.fromhex('4e714e71'))
    # GB: the player starts last. Burnout's grid ($c230: 7 places, 1 = front .. 7 = back; 8 with
    # 90_racers.py) gives the player place $20c8 = 4 (set at $bf00 unless 2 players) -> the last
    assert m[0xbf00 - 0x8000:0xbf06 - 0x8000] == bytes.fromhex('31fc000420c8')  # move.w #4,$20c8.w
    put(m, 0xbf02, struct.pack('>H', RACERS))
    # GB contacts (road.s bump): Burnout's racer contacts off: the player's ($d174, from $8bd4) and
    # each AI racer's loop over the others ($b852..$bab6, in the AI update $b708) -> bra.w $baba
    assert m[0x8bd4 - 0x8000:0x8bd8 - 0x8000] == bytes.fromhex('6100459e')  # bsr.w $d174
    put(m, 0x8bd4, bytes.fromhex('4e714e71'))
    assert m[0xb852 - 0x8000:0xb858 - 0x8000] == bytes.fromhex('b3c86700025c')  # cmpa.l a0,a1 / beq.w $bab2
    put(m, 0xb852, struct.pack('>Hh', 0x6000, 0xbaba - 0xb854) + bytes.fromhex('4e71'))
    finish(m)
    print('50_road: on-road objects per slot %s' % [len(rs) for rs in r['roads']])
