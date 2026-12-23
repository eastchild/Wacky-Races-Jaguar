"""GB music on Burnout's DSP mixer (src/music.s): the GB's own sound driver (GHX, one copy per GB
bank: $20 the race tunes and jingles, $21 the menus') translated to the 68000 (tools/ghx68.py +
src/gbapu.s -> build/ghx20.s, ghx21.s; checked by tools/ghxtest.py), its GB bank (code and scores)
in the cart; the race effects and the waveforms from tools/gbmusic.py (build/gbmusic/):
- race module: the DSP's song sequencer is skipped ($f1b062 -> $f1b09a, its PCM stream and voice
  mixing): voices 0-9 keep what the 68000 writes (Burnout's sounds are voices 10-17, their commands
  untouched); music.s (MENU 0) runs every VBlank first in the $c268 chain (then road.s, hud.s) and
  feeds voices 0-3 from the GB channels' state per frame; the race jingles on road.s's
  JING (CHECK POINT, shields, ENDURANCE eliminated, finish) and at the start;
  src/dspfix.s at each mixer pass: voices 0-3 off their sample restart at its start (the mixer's
  pointer write-back undid music.s's sample changes: buzz);
- title module (the menus): its own DSP program (a different player) is swapped for the race's
  (patched) while gbmenu runs: music.s (MENU 1) menuin before gbmenu ($846e), menuout on the way to
  the race ($a3a4); gbmenu's ISR calls it through MUSV, the tune = MSONG (GB bank $21 song);
- menu effects (GB bank $21's, gbmusic.MSFX) on gbmenu's MSFXQ, as the race's;
- in the cart: the effects' streams, the GB waveforms as looped 8-bit samples (4 duties, the wave RAMs, noise
  15 / 7 bits; read by the DSP from the cart) and step tables (GB f -> 16.16 step)."""
import json, os, re, struct
import ghx68, gbrace, gbmusic

RACE = 0x99e4b0
TITLE = 0x994e08
DSP = 0x108a0 - 0xf1b000  # race module address of a DSP address
DSPEND = 0x120f8  # end of the race module's DSP program (copied by its $ddc2)
RATE = 26590906 / (8 * 133)  # the mixer's rate: Jerry timer 1, prescaler 7, divider $84 (DSP $f1bb0e)
SMAX = 0x3ffff  # step < 4: the mixer moves its pointer by one long at most per output sample ($f1b204)
LEN = 2048  # loop length of the periodic samples (32-byte cycles); the mixer checks the end once per
# pass (208 samples x < 4 bytes), so every sample's data runs on for another loop length
AMP = 112  # sample amplitude
VSTEP = 0x0c00  # voice volume per GB volume step; shortcut: set by ear in Virtual Jaguar, check on hardware
RAREA = 0x48538  # end of the old bike area (10_cars stops at src/ram.inc RGHX, then RMV: 52 bytes, zero per race)
SFX = [0, 1, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]  # = tools/gbmusic.py SFX (bank $20 effects; music.s SFXQ)
DUTY = ('00000001', '10000001', '10000111', '01111110')  # GB 12.5 / 25 / 50 / 75 %


def sample(cycle, n):
    """cycle (values) repeated over 2 x n bytes (loop length n)."""
    return bytes(v & 255 for v in (cycle * (2 * n // len(cycle) + 1))[:2 * n])


def lfsr(seven):
    out, l = [], 0x7fff
    for _ in range(127 if seven else 32767):
        b = (l ^ l >> 1) & 1
        l = l >> 1 | b << 14
        if seven:
            l = l & ~0x40 | b << 6
        out.append(-AMP if l & 1 else AMP)
    return out


def steps(hz):
    return struct.pack('>%dI' % len(hz), *(min(SMAX, round(h / RATE * 65536)) for h in hz))


def songs(d, names):
    """-> cart table of (.l stream, .l loop point (1: the end)) per name (None: none)."""
    t = b''
    for n in names:
        if n is None:
            t += bytes(8)
            continue
        b = open(os.path.join(d, n + '.bin'), 'rb').read()
        a = cart(b[4:])
        loop = struct.unpack('>I', b[:4])[0]
        t += struct.pack('>II', a, 1 if loop == 0xffffffff else a + loop)
    return cart(t)


def ghx(bank, waves, nw, place):
    """-> cart address of the 68000 GHX driver of GB bank $20 / $21 (src/gbapu.s: +0 init, +4 frame,
    +8 save, +12 reset), cart address of the bank's image (the driver's a4 + $4000)."""
    b = open(gbrace.ROM, 'rb').read()[bank * 0x4000:(bank + 1) * 0x4000]
    src = os.path.join(ROOT, 'build', 'ghx%x.s' % bank)
    open(src, 'w').write(ghx68.source(b))
    return place(asm(src, WAVES=waves, NW=nw)), cart(b)


def apply(mods):
    m = mods[RACE]
    # music.s starts the tune once CDF > the last BEEPS entry; CDF stops at NCD (40_hud.py)
    beeps = [int(x) for x in re.search(r'^BEEPS:\s+dc\.w\s+([\d,]+)', open(os.path.join(ROOT, 'src', 'music.s')).read(), re.M)[1].split(',')]
    assert len(json.load(open(os.path.join(ROOT, 'build', 'gbcount', 'count.json')))['seq']) > beeps[-1], 'the race tune would never start'
    d = os.path.join(ROOT, 'build', 'gbmusic')
    o = 0xf1b062 + DSP - 0x8000  # movei #$f1bb70,r0 / load (r0),r1 -> movei #$f1b09a,r0 / jump (r0)
    assert m[o:o + 8].hex() == '9800bb7000f1a401', m[o:o + 8].hex()
    m[o:o + 8] = bytes.fromhex('9800b09a00f1d000')  # (delay slot: subq #1,r1, unused after)
    # each pass's voices: first src/dspfix.s (voices 0-3 off their sample restart at its start), in
    # the skipped sequencer: movei #$f1bbb8,r14 / movei #$80,r15 at $f1b128 -> movei #fix,r0 / jump (r0)
    fix = asm('dspfix.s')
    assert len(fix) <= 0xf1b6ee - 0xf1b406
    put(m, 0xf1b406 + DSP, fix)
    o = 0xf1b128 + DSP - 0x8000
    assert m[o:o + 12].hex() == '980ebbb800f1980f00800000', m[o:o + 12].hex()
    m[o:o + 12] = bytes.fromhex('9800b40600f1d000e400e400')
    wave = open(os.path.join(d, 'waves.bin'), 'rb').read()
    smp = [sample([AMP if b == '1' else -AMP for b in du for _ in range(4)], LEN) for du in DUTY]
    for w in range(0, len(wave), 16):
        smp.append(sample([(2 * (x >> s & 15) - 15) * AMP // 15 for x in wave[w:w + 16] for s in (4, 0)], LEN))
    smp += [sample(lfsr(False), 32767), sample(lfsr(True), 127 * 16)]
    lens = [LEN] * (len(smp) - 2) + [32767, 127 * 16]
    at = [cart(s) for s in smp]
    sq = cart(steps([131072 / (2048 - f) * 32 for f in range(2048)]))
    wv = cart(steps([65536 / (2048 - f) * 32 for f in range(2048)]))
    nz = cart(steps([524288 / ((n & 7) or 0.5) / 2 ** ((n >> 4) + 1) for n in range(256)]))  # 1 LFSR step per byte
    nw = len(wave) // 16
    assert nw <= 32, nw  # CHT: 32 samples per channel
    cht = b''
    for tab, sels in ((sq, range(4)), (sq, range(4)), (wv, range(4, 4 + nw)), (nz, (4 + nw, 5 + nw))):
        cht += (struct.pack('>I', tab) + b''.join(struct.pack('>II', at[s], lens[s]) for s in sels)).ljust(260, b'\0')
    data = dict(CHT=cart(cht), VOL=cart(struct.pack('>16H', *(v * VSTEP for v in range(16)))))
    waves = cart(wave)  # the driver's wave RAM loads -> sel (src/gbapu.s apuwave)
    tunes = [int(x) for x in re.search(r'^TUNES:\s+dc\.b\s+([\d,]+)', open(os.path.join(ROOT, 'src', 'music.s')).read(), re.M)[1].split(',')]
    assert tunes == gbmusic.SONGS, tunes
    # race: called at the end of the VBlank ISR (late.s + 24), interruptible: in it, the frame did not fit
    # in 1/60 s on a real bus
    jmp, late = struct.unpack('>HI', m[0x8cb2 - 0x8000:0x8cb8 - 0x8000])  # jmp late + 20 (50_road.py)
    assert jmp == 0x4ef9
    g, gb = ghx(0x20, waves, nw, ramcode)
    code = ramcode(asm('music.s', MENU=0, GHX=g, GBANK=gb, RBASE=RBASE,
                    SFXS=songs(d, ['sfx%d' % s if s in SFX else None for s in range(max(SFX) + 1)]),
                    ETAB=cart(open(os.path.join(d, 'engines.bin'), 'rb').read()), **data))
    o = late + 4 - RAMCODE[0]
    assert RAMCODE[1][o:o + 4] == bytes(4)
    RAMCODE[1][o:o + 4] = struct.pack('>I', code)
    ram = open(os.path.join(ROOT, 'src', 'ram.inc')).read()
    rmv, rghx = (int(re.search(r'^%s\s+equ\s+\$([0-9a-f]+)' % k, ram, re.M)[1], 16) for k in ('RMV', 'RGHX'))
    assert rghx + 512 <= rmv and rmv + 52 <= RAREA, (hex(rghx), hex(rmv))
    put(m, rmv, bytes(52))
    # Burnout's own sounds (engines, skids, crashes: DSP voices 10-17, scaled by $2088) off: its
    # volume set ($2088 = option $2042 x fade) -> clr.l $2088.w; every other write is a constant 0
    assert m[0xb1d2 - 0x8000:0xb1d6 - 0x8000].hex() == '21c02088'
    m[0xb1d2 - 0x8000:0xb1d6 - 0x8000] = bytes.fromhex('42b82088')
    # its speech (PCM stream $f1bb94, scaled by $2084: "best lap" / "best time" at a lap's end, laps
    # left; posted by the engines' list $e0e8-$e104) off the same way: $2084 = option $2040 x fade -> 0
    assert m[0xb1e2 - 0x8000:0xb1e6 - 0x8000].hex() == '21c02084'
    m[0xb1e2 - 0x8000:0xb1e6 - 0x8000] = bytes.fromhex('42b82084')
    # menus: the race's DSP program (patched above), its stop command clear
    img = bytes(m[DSP + 0xf1b000 - 0x8000:DSPEND - 0x8000])
    assert len(img) % 4 == 0 and img[0xf1bb80 - 0xf1b000:][:4] == bytes(4)
    t = mods[TITLE]
    j, gbmenu = struct.unpack('>HI', t[0x846e - 0x8000:0x8474 - 0x8000])  # jmp gbmenu (30_menu.py)
    assert j == 0x4ef9
    g, gb = ghx(0x21, waves, nw, cart)
    mcode = cart(asm('music.s', MENU=1, GHX=g, GBANK=gb, DSPIMG=cart(img), DSPLEN=len(img),
                     GBMENU=gbmenu, RBASE=RBASE, **data,
                     SFXS=songs(d, ['msfx%d' % s if s in gbmusic.MSFX else None for s in range(max(gbmusic.MSFX) + 1)])))
    put(t, 0x846e, struct.pack('>HI', 0x4ef9, mcode + 4))  # jmp menuin
    assert t[0xa3a4 - 0x8000:0xa3ac - 0x8000].hex() == '21fc000097dc209e'  # move.l #$97dc,$209e.w
    put(t, 0xa3a4, struct.pack('>HIH', 0x4ef9, mcode + 8, 0x4e71))  # jmp menuout
    # the way to the race (white screen after the course card; the GB goes from its card's jingle
    # straight to the start wipe): Burnout's 40-frame fade-out wait (trap #3 = d0 frames) -> 1, and
    # its race song + samples load / delta decode $9e3a (~0.75 s) dropped: the sequencer is skipped
    assert t[0xa428 - 0x8000:0xa42c - 0x8000].hex() == '70284e43'  # moveq #$28,d0 / trap #3
    put(t, 0xa428, bytes.fromhex('7001'))
    assert t[0xa472 - 0x8000:0xa476 - 0x8000].hex() == '6100f9c6'  # bsr.w $9e3a
    put(t, 0xa472, bytes.fromhex('4e714e71'))
    # ... and its restore of the sample table $1ffc00 that $9e3a saved ($ac130: never written now, so
    # the race read its engine sample through old RAM: hang at the start when RAM is not zero)
    assert t[0xa51e - 0x8000:0xa520 - 0x8000].hex() == '6716'  # beq $a536
    put(t, 0xa51e, b'\x60')  # bra
    print('60_music: GB sound driver on the 68000 (banks $20, $21), %d waves, cart up to %06x' % (nw, mcode))
