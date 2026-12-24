"""The racer structs ($a4 bytes each) move from Burnout's $6ba0c (7 racers, other data right after:
the palette descriptor $6be88) to RBASE, room for 8 (the GB's 8 cars). Runs last: every absolute
68000 operand into the old array (the original race module disassembled from its entries, tools/
rdis68.py) whose bytes are still the original ones, and the GPU / DSP `movei`s into it, get the new
address; our own code (road.s, hud.s, carpal.s, ...) uses RBASE. The module image held the array
as zeros (cleared by every race load): the module entry $8000 clears the new one (RCLR stub).
Then the 8th racer: the opponent count, Burnout's 7-racer loops, the grid and racer 7's palette."""
import os, struct, sys

RACE = 0x99e4b0
OLD, SIZE = 0x6ba0c, 0xa4
OLD_END = OLD + 7 * SIZE  # $6be88
NEW_N = 8
# the listing's entries (RELAY.md: build/race.asm), 68000 code $8000-$1088c
ENTRIES = (0x8000, 0x100c6, 0xfbfa, 0xfd38, 0xff22, 0xff76, 0xffca, 0x1001e, 0x10072, 0x102b8, 0x1014e,
           0x10152, 0x102a4, 0x102a8, 0x102ac, 0x102b0, 0x102b4)
GPUDSP = ((0x108a0, 0x120f8), (0x12100, 0x13030), (0x13040, 0x14000))  # DSP, GPU 1P, GPU 2P (movei)


def apply(mods):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import rdis68
    m = mods[RACE]
    orig = open(os.path.join(ROOT, 'build', 'mods', 'm%06x.bin' % RACE), 'rb').read()
    assert not any(orig[OLD - 0x8000:OLD_END - 0x8000]), 'the old array is not zeros'
    assert not any(m[RBASE - 0x8000:RBASE - 0x8000 + NEW_N * SIZE]) if RBASE - 0x8000 < len(m) else True
    new = lambda v: v - OLD + RBASE
    code, _, _ = rdis68.disasm(orig, 0x8000, ENTRIES, (0x8000, 0x10890))
    done = skipped = 0
    for pc, i in code.items():
        b = i.bytes
        for k in range(2, len(b) - 3, 2):
            v = struct.unpack('>I', b[k:k + 4])[0]
            if OLD <= v < OLD_END:
                a = pc + k - 0x8000
                if m[a:a + 4] == b[k:k + 4]:
                    m[a:a + 4] = struct.pack('>I', new(v))
                    done += 1
                else:
                    skipped += 1  # instruction rewritten by an earlier patch (our code uses RBASE)
    gd = 0
    for lo, hi in GPUDSP:  # movei #imm,rn: $9800 | n, then the immediate's low word, high word
        for a in range(lo - 0x8000, hi - 0x8000 - 4, 2):
            if orig[a] & 0xfc == 0x98 and orig[a + 1] & 0xe0 == 0:
                lw, hw = struct.unpack('>HH', orig[a + 2:a + 6])
                v = hw << 16 | lw
                if OLD <= v < OLD_END and m[a + 2:a + 6] == orig[a + 2:a + 6]:
                    m[a + 2:a + 6] = struct.pack('>HH', new(v) & 0xffff, new(v) >> 16)
                    gd += 1
    print('90_racers: %d 68000 operands, %d GPU/DSP movei moved to $%x (%d left to earlier patches)' % (done, gd, RBASE, skipped))
    assert done == 252 and gd == 4, (done, gd)  # 253 operands in the listing ($a680: under 40_hud's bra.w); GPU 1P x2, 2P x2
    # the module entry: clear the new array, road.s's variables (ram.inc RVARS) .. hud.s's BPEND, hud.s's
    # WSTG .. WFUL (never set before use: a ghost shot crashed an opponent at the first start on a RAM
    # that is not zero at power-on: jagemu, the console), copy the race's code to RAM (build.py ramcode), then the
    # instruction replaced (move.w $20ae.w,$6e4be.l)
    assert m[0:8] == bytes.fromhex('33f820ae0006e4be')
    stub = cart(bytes.fromhex('48e780c0')  # movem.l d0/a0-a1,-(sp)
                + b''.join(struct.pack('>HIHH', 0x41f9, at, 0x303c, n // 4 - 1)  # lea at,a0 / move.w #n/4-1,d0
                           + bytes.fromhex('4298' '51c8fffc')  # .c: clr.l (a0)+ / dbra d0,.c
                           for at, n in ((RBASE, NEW_N * SIZE), (0x161e20, 0x11c), (0x163f80, 0x24)))
                + struct.pack('>HII', 0x23fc, 4, 0x164704)  # move.l #4,$164704: the OP list's STOP (40_hud.py)
                + struct.pack('>HIHIHH', 0x41f9, cart(bytes(RAMCODE[1])), 0x43f9, RAMCODE[0], 0x303c, len(RAMCODE[1]) // 4 - 1)
                + bytes.fromhex('22d8' '51c8fffc')  # .m: move.l (a0)+,(a1)+ / dbra d0,.m
                + bytes.fromhex('4cdf0301' '33f820ae0006e4be' '4e75'))  # movem.l (sp)+,d0/a0-a1 / the original / rts
    RAMCODE[2] = 0  # copied: no more ramcode() after this
    m[0:8] = struct.pack('>HI', 0x4eb9, stub) + bytes.fromhex('4e71')  # jsr stub / nop
    # 8 racers (Burnout races 7): the count and the 7-racer loops / tables
    def word(a, old, new):
        o = a - 0x8000
        assert m[o:o + len(old) // 2].hex() == old, hex(a)
        m[o:o + len(new) // 2] = bytes.fromhex(new)
    word(0x828a, '33fc00060006e4c0', '33fc00070006e4c0')  # move.w #6,$6e4c0: opponents (GPU loops too)
    for a in (0x998e, 0xbf18, 0xd83e):  # moveq #6,d7: line crossing, grid, the player's place $6e4c2
        word(a, '7e06', '7e07')
    # Burnout's place graphic (hidden by the GB HUD) off, the place $6e4c2 kept: its tables have 7
    # entries, place 8 jumped to $b84e75, odd: a 68000 address error at each start (not in VJ)
    word(0xd85e, '3c390006e4c2', '4e750006e4c2')  # rts
    word(0xbe42, '7006', '7007')  # race-start init (speeds $c0b0: 8 words per course, the 8th = the 7th)
    word(0x9d6a, '7e02', '7e03')  # pace of the last racers: 4-6 -> 4-7
    # Burnout's work nobody sees or hears any more, every frame (~3 ms: a big banner took the frame over 1/60 s,
    # the picture stayed shifted): off
    word(0x9dc6, '41f9', '4e75')  # the CLUT flash (entries 13-14: unused by our cars)
    word(0xdad2, '2039', '4e75')  # the speedometer, drawn in Burnout's hidden HUD
    word(0xed80, '2079', '4e75')  # the map's dots, same
    word(0xe092, '2039', '4e75')  # the engine sounds (DSP voices 10-17: volume 0, 60_music.py); $c1ae8 still set before
    # per-racer update: 7 x bsr $b708 unrolled -> the last lea / bsr = jsr a stub doing two
    stub = cart(bytes.fromhex('41e800a4' '4eb90000b708' '41e800a4' '4ef90000b708'))
    word(0x9d3e, '41e800a4610019c4', '4eb9%08x4e71' % stub)
    # $b780 divs.w d0,d1: d0 = 0 when a racer is exactly at its path's next point, and no exception vector is
    # set: the race hung. neg.l d0 / move.l $28(a0),d1 -> jsr the same with d0.w never 0
    word(0xb772, '448022280028', '4eb9%08x' % cart(bytes.fromhex('4480' '4a40' '6602' '7001' '22280028' '4e75')))
    # grid ($c230: 7 x (distance, x), 20_tracks.py scaled it): an 8th place behind, the last row's x
    g = [struct.unpack('>ii', m[0xc230 - 0x8000 + 8 * i:0xc238 - 0x8000 + 8 * i]) for i in range(7)]
    assert [x for p, x in g] == [0, -0x7800, 0x7800] * 2 + [0], g
    g.append((8 * g[0][0], -0x7800))
    word(0xbf06, '41f90000c230', '41f9%08x' % cart(b''.join(struct.pack('>ii', *e) for e in g)))
    word(0xbf0c, '43f9%08x' % new(0x6bde4), '43f9%08x' % (RBASE + 7 * SIZE))  # lea racer 6 -> 7 (filled backwards)
    # racer 7's palette: Burnout's 7-word $be14 gives racers 0-6 CLUT blocks (descriptor +$10 = the OP
    # phrase 2 high long += block << 9 at $bde8); racer 7 takes entries 4-7 of block 0 (2 bpp: INDEX =
    # CLUT index / 2 = 2, bits 6-12 of the long; carpal writes its colours there)
    lst = struct.unpack('>I', m[0xbdd8 - 0x8000:0xbddc - 0x8000])[0]  # 10_cars' list ($bdd6 lea)
    ds = [struct.unpack('>I', m[lst - 0x8000 + 4 * i:lst - 0x7ffc + 4 * i])[0] for i in range(32)]
    assert len(set(ds)) == 32
    for i in (7, 15, 23, 31):  # the 4 tables of 8 at $bdd6 (+0 +$20 +$40 +$60): entry 7
        o = ds[i] + 0x10 - 0x8000
        m[o:o + 4] = struct.pack('>I', struct.unpack('>I', m[o:o + 4])[0] + (2 << 6))
