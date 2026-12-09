"""GB music -> build/gbmusic/: songN.bin (the 9 race tunes, N = GB song of bank $20), menuN.bin (the
menu tunes, bank $21's song N), jingleN.bin (the race jingles, bank $20's song N), sfxN.bin (the race
effects SFX, bank $20's effect N: log_sfx), engines.bin (per GB racer id: its engine's wave) + waves.bin
(every wave RAM loaded, 16 bytes each: the menu tunes sweep it frame by frame).
The GB's sound driver ("GHX Sound Engine v0926", one copy per bank: $20 = the race tunes, $21 =
the title / menus', the same code) is run in PyBoy from the title screen: the frame
update (0:008f, jp $4003) is pointed at the song's bank and song N started there (A = N, C = 0, PC = $4000). Hooks on its APU writes
(ldh ($ffXX),a; set 7,(hl) on NRx4 = trigger) and its wave RAM load (20:4bfe) log the registers per
frame; the order list reload (20:42af) gives the intro start, the loop start and the loop end. Songs
4 and 3 of bank $21 (intro, course card) never reload it: they end on a short loop (16 / 64 frames,
found in the channels' state: period()), which the GB never reaches (the next scene's song comes first).
Race jingles (bank 1 calls 0:00e1 = save the tune ($400c), then 0:00d2 = song B; the driver plays
the tune on from where it was at the jingle's end): logged with the save flag set ($c339 = $ff,
saved song 13), the end = the frame the driver goes back ($c30e): header loop = -1. 3 (start) and
9 (finish) loop instead (168 frames from 373), 5 (ENDURANCE eliminated) ends in a held note with a
slow vibrato that never repeats exactly: its last half is looped (period()'s fallback).
A small APU model (envelopes 64 Hz, length 256 Hz; no sweep: never used) turns them into the 4
channels' state per frame, (volume 0-15, sel, f): sel = duty (ch 1-2), the wave RAM (waves.bin
index), NR43 bit 3 (noise); f = 11-bit frequency (ch 1-3) or NR43 (noise). Stream (src/music.s): per
frame a mask byte (bit c = channel c changed) then 3 bytes per changed channel: vol, sel << 11 | f;
$ff = loop (songN.bin header: .l loop offset; every channel is written again there).
Song of each GB location (Arkansas .. Mississippi): SONGS (PyBoy, the scenes' $cade); menu songs (the
bank 0 calls of 0:0078, B = song, logged in PyBoy): MENU."""
import os, re, sys, struct, collections
from pyboy import PyBoy
import gbrace

OUT = os.path.join(gbrace.BUILD, 'gbmusic')
SONGS = [13, 12, 15, 10, 14, 11, 2, 0, 1]  # GB song of locations 0-8 (= Burnout slots, 20_tracks.py)
MENU = [4, 1, 0, 2, 3, 7]  # bank $21: intro, language / OPTIONS, title, racer / course select, card, podium
JINGLES = [3, 4, 5, 6, 7, 9]  # bank $20: start, CHECK POINT, eliminated, shields 208 / 176, finish (01:52b5 ..)
FR = 4194304 / 70224  # GB frames per second
TUNES = ([(0x20, s, 'song%d' % s) for s in SONGS] + [(0x21, s, 'menu%d' % s) for s in MENU] +
         [(0x20, s, 'jingle%d' % s) for s in JINGLES])
SFX = [0, 1, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]  # bank $20 effects the port plays (01 calls
# of 0:00c3): countdown beep / start, bushes, bridge posts and racer bumps, stunned, ramp, turbo,
# explosion and kind-1 hit, opponent's shot, roulette, its end and TIME TRIAL's W, projectiles 5-7 /
# 8-10, freeze, kind-$ff hit
ENGINE = 0x4681  # bank 1: the engine effect (2-4: channel 3 only, the background) of GB racer id C1C3
SFXK, SFXN, SFXR = 2, 600, 16  # effect started at frame SFXK, frames logged, end = SFXR frames as without it
ONESHOT = 4000  # frames: every looping song has reloaded its order list twice by then (race song 0: 3841)


def sites():
    """The driver's APU writes: [(address, register)], triggers [(address of set 7,(hl), NRx4)]."""
    asm = open(os.path.join(gbrace.HERE, '..', '..', 'analysis', 'disasm', 'bank_20.asm')).read().splitlines()
    w, t = [], []
    for i, l in enumerate(asm):
        m = re.match(r'\s+([0-9a-f]{4}): e0 ([123][0-9a-f])\s', l)
        if m:
            w.append((int(m[1], 16), int(m[2], 16)))
        m = re.match(r'\s+([0-9a-f]{4}): 21 ([12][0-9a-f]) ff\s', l)
        if m and ' cb fe ' in asm[i + 1]:
            t.append((int(asm[i + 1].split(':')[0], 16), int(m[2], 16)))
    rom = open(gbrace.ROM, 'rb').read()
    same = lambda a: rom[0x80000 + a - 0x4000:][:3] == rom[0x84000 + a - 0x4000:][:3]  # bank $21's copy
    assert len(w) == 64 and len(t) == 13 and all(same(a) for a, _ in w + t + [(0x4bfe, 0), (0x42af, 0)]), (len(w), len(t))
    return w, t


def log_all():
    """-> {name: (events [(frame, reg, value | $100 = trigger | 16 wave bytes)], order reload frames, frames,
    ended: a jingle's end)}"""
    p = gbrace.boot()
    p.tick(3800, False)  # title screen (its tune: bank $21)
    title = io_state(p)
    st = {}

    def guard(site):  # hooks on adjacent instructions made PyBoy loop forever once (4c34 / 4c36)
        st['n'] += 1
        if st['n'] > 3000:
            sys.exit('gbmusic: hook runaway at %s, frame %d' % (site, st['f']))

    def inj(_):
        p.memory[0x2000] = st['bank']
        if not st['go']:
            st['go'] = 1
            r = p.register_file
            r.A, r.C, r.PC = st['song'], 0, 0x4000
            if st['jingle']:  # as 0:00e1 ($400c) would leave it: a tune saved
                p.memory[0xc339], p.memory[0xc31c] = 0xff, 13

    def wr(k):  # k = (address, register, bank): the other bank's copy runs the title's tune
        if k[2] != st['bank']:
            return
        guard(k[0])
        st['ev'].append((st['f'], k[1], p.register_file.A))

    def tr(k):
        if k[2] != st['bank']:
            return
        guard(k[0])
        st['ev'].append((st['f'], k[1], 0x100))

    def wave(bank):  # 20:4bfe: DE = the 16 bytes about to be copied to $ff30
        if bank != st['bank']:
            return
        guard('wave')
        de = p.register_file.D << 8 | p.register_file.E
        st['ev'].append((st['f'], 0x30, bytes(p.memory[de + i] for i in range(16))))

    def order(bank):
        if bank != st['bank']:
            return
        guard('order')
        st['loops'].append(st['f'])
    w, t = sites()
    p.hook_register(0, 0x8f, inj, None)
    for bank in (0x20, 0x21):
        for a, r in w:
            p.hook_register(bank, a, wr, (a, r, bank))
        for a, r in t:
            p.hook_register(bank, a, tr, (a, r, bank))
        p.hook_register(bank, 0x4bfe, wave, bank)
        p.hook_register(bank, 0x42af, order, bank)
    res = {}
    for bank, s, name in TUNES:
        title.seek(0)
        p.load_state(title)
        st.update(f=0, go=0, loops=[], ev=[], song=s, bank=bank, jingle=name.startswith('jingle'))
        ended = False
        while len(st['loops']) < 3 and (st['f'] < ONESHOT or len(st['loops']) > 1):
            st['n'] = 0
            p.tick(1, False)
            st['f'] += 1
            if st['f'] > 2 and p.memory[0xc30e] != s:  # a jingle over: back to the saved tune (this frame not kept)
                assert st['jingle'], (s, st['f'])
                ended = True
                st['f'] -= 1
                break
            assert st['f'] < 20000, (s, st['f'])
        res[name] = (st['ev'], st['loops'], st['f'], ended)
    p.stop(False)
    return res


def log_sfx():
    """-> {id: rows} of the effects (SFX and the engines 2-4) from their start: per channel the GB's
    state while the effect holds it (its definition 20:7d6e, 5 bytes: channels 1-4), (255, 0, 0)
    otherwise. Two runs from the title (song 13 of bank $20 under it): with the effect started at
    frame SFXK (20:4015, A = id) and without (that frame's update skipped too: 20:4de0, ret); a
    channel is held until the first SFXR frames equal to the run without it (channel 3, whose race
    background is the engine: silent)."""
    p = gbrace.boot()
    p.tick(3800, False)
    title = io_state(p)
    st = {}

    def inj(_):
        p.memory[0x2000] = 0x20
        r = p.register_file
        if st['f'] == 0:
            r.A, r.C, r.PC = 13, 0, 0x4000
        elif st['f'] == SFXK:
            r.A, r.PC = (st['id'], 0x4015) if st['id'] is not None else (0, 0x4de0)

    def wr(k):
        if k[2] == 0x20:
            st['ev'].append((st['f'], k[1], 0x100 if k[3] else p.register_file.A))

    def wave(bank):
        if bank == 0x20:
            de = p.register_file.D << 8 | p.register_file.E
            st['ev'].append((st['f'], 0x30, bytes(p.memory[de + i] for i in range(16))))
    w, t = sites()
    p.hook_register(0, 0x8f, inj, None)
    for bank in (0x20, 0x21):
        for a, r in w + t:
            p.hook_register(bank, a, wr, (a, r, bank, (a, r) in t))
        p.hook_register(bank, 0x4bfe, wave, bank)

    def run(i):
        title.seek(0)
        p.load_state(title)
        st.update(f=0, ev=[], id=i)
        for st['f'] in range(SFXN):
            p.tick(1, False)
        return sim(st['ev'], SFXN)
    base, rom, res = run(None), open(gbrace.ROM, 'rb').read(), {}
    for i in SFX + [2, 3, 4]:
        df = rom[0x20 * 0x4000 + 0x7d6e - 0x4000 + 5 * i:][:5]
        rows = run(i)
        same = lambda f, c: rows[f][c][0] == 0 if c == 2 else rows[f][c] == base[f][c]
        end = [next((f for f in range(SFXK + 1, SFXN - SFXR) if all(same(g, c) for g in range(f, f + SFXR))), SFXN)
               if df[c] & (0x7f if c == 0 else 0xff) else 0 for c in range(4)]
        res[i] = [[rows[f][c] if f < end[c] else (255, 0, 0) for c in range(4)] for f in range(SFXK + 1, max(end))]
    p.stop(False)
    return res


def io_state(p):
    import io
    b = io.BytesIO()
    p.save_state(b)
    return b


def sim(ev, n):
    """-> per frame 0..n-1: 4 x (vol, sel, f), (0, 0, 0) when silent (sel of the wave channel = its 16
    wave RAM bytes)."""
    byf = collections.defaultdict(list)
    for f, r, v in ev:
        byf[f].append((r, v))
    ch = [dict(freq=0, duty=2, env=0, vol=0, per=0, up=0, t=0.0, on=0, ln=0, le=0) for _ in range(4)]
    dac, lvl, wave, nr51 = 0, 0, None, 0xff
    rows = []
    for f in range(n):
        for r, v in byf.get(f, ()):
            if r == 0x30:
                wave = v
                continue
            if r >= 0x24:
                if r == 0x25:
                    nr51 = v
                else:
                    assert r == 0x26 or (r == 0x24 and v == 0x77), (hex(r), v)  # NR50 at its maximum
                continue
            c, k = divmod(r - 0x10, 5)
            h = ch[c]
            if k == 0:
                if c == 2:
                    dac = v >> 7
                    h['on'] &= dac
                else:
                    assert not v & 0x77, 'sweep'
            elif k == 1:
                if c < 2:
                    h['duty'] = v >> 6
                h['ln'] = 256 - v if c == 2 else 64 - (v & 63)
            elif k == 2:
                if c == 2:
                    lvl = v >> 5 & 3
                else:
                    h['env'] = v
                    if not v & 0xf8:  # DAC off
                        h['on'] = 0
            elif k == 3:
                h['freq'] = v if c == 3 else h['freq'] & 0x700 | v
            else:
                if v != 0x100:  # $100: set 7,(hl) (the hardware reads NRx4 back: only bit 6 kept)
                    if c < 3:
                        h['freq'] = h['freq'] & 0xff | (v & 7) << 8
                    h['le'] = v >> 6 & 1
                if v & 0x180:
                    if c == 2:
                        h['on'] = dac
                    else:
                        h['on'] = 1 if h['env'] & 0xf8 else 0
                        h['vol'], h['up'], h['per'], h['t'] = h['env'] >> 4, h['env'] >> 3 & 1, h['env'] & 7, 0.0
                    if h['ln'] <= 0:
                        h['ln'] = 256 if c == 2 else 64
        row = []
        for c, h in enumerate(ch):
            v = ((0, 15, 7, 3)[lvl] if c == 2 else h['vol']) if h['on'] else 0
            if not (nr51 >> c | nr51 >> c + 4) & 1:  # shortcut: panning ignored (mono), only both sides off
                v = 0
            sel = h['duty'] if c < 2 else h['freq'] >> 3 & 1 if c == 3 else wave
            row.append((v, sel, h['freq']) if v else (0, 0, 0))
        rows.append(row)
        for c, h in enumerate(ch):  # the frame's time: envelopes 64 Hz, lengths 256 Hz
            if c != 2 and h['per'] and h['on']:
                h['t'] += 64 / FR
                while h['t'] >= h['per']:
                    h['t'] -= h['per']
                    h['vol'] = min(15, h['vol'] + 1) if h['up'] else max(0, h['vol'] - 1)
            if h['le'] and h['on']:
                h['ln'] -= 256 / FR
                if h['ln'] <= 0:
                    h['on'] = 0
    return rows


def period(rows):
    """-> (s, P): rows[s:] repeats with the shortest period P (from the end), s the earliest such frame."""
    n = len(rows)
    P = next((P for P in range(1, n // 3) if rows[n - 3 * P:n - P] == rows[n - 2 * P:n]), None)
    if P is None:  # shortcut: no exact repeat (jingle 5's held note), the last half looped (a seam)
        return n // 2, n - n // 2
    s = n - P
    while s and rows[s - 1] == rows[s - 1 + P]:
        s -= 1
    return s, P


def enc(rows, loop):
    """Stream of rows; $ff then back to rows[loop] (written in full there; loop None: the end, header
    -1). -> header + stream"""
    b, prev, at = bytearray(), None, 0
    for i, row in enumerate(rows):
        if i == loop:
            prev, at = None, len(b)
        m = [c for c in range(4) if prev is None or row[c] != prev[c]]
        b.append(sum(1 << c for c in m))
        for c in m:
            v, s, f = row[c]
            b += bytes((v, s << 3 | f >> 8, f & 255))
        prev = row
    b.append(0xff)
    return struct.pack('>I', 0xffffffff if loop is None else at) + bytes(b)


def dec(data, n):
    """Self-check: n frames of a stream from enc()."""
    at, b, i, cur, out = struct.unpack('>I', data[:4])[0], data[4:], 0, [None] * 4, []
    while len(out) < n:
        m = b[i]
        i += 1
        if m == 0xff:
            if at == 0xffffffff:
                break
            i = at
            continue
        for c in range(4):
            if m >> c & 1:
                cur[c] = (b[i], b[i + 1] >> 3, (b[i + 1] & 7) << 8 | b[i + 2])
                i += 3
        out.append(list(cur))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    songs = {s: (sim(ev, n), loops, ended) for s, (ev, loops, n, ended) in log_all().items()}
    sfx = log_sfx()
    waves = sorted({row[2][1] for rows in [r for r, _, _ in songs.values()] + list(sfx.values()) for row in rows
                    if row[2][0] and row[2][0] != 255})
    assert len(waves) <= 32, len(waves)  # sel: 5 bits
    for s, (rows, loops, ended) in songs.items():
        rows = [[(v, waves.index(w), f) if c == 2 and v else (v, w, f) for c, (v, w, f) in enumerate(r)] for r in rows]
        rows = rows[loops[0]:loops[2] if len(loops) == 3 else None]
        if len(loops) == 3:
            n1 = loops[1] - loops[0]
            if rows[:n1] == rows[n1:]:  # intro = loop (the whole tune loops): stored once
                rows, loop = rows[:n1], 0
            else:
                loop = n1
        elif ended:
            loop = None
        else:  # ends on a short loop
            loop, P = period(rows)
            rows = rows[:loop + P]
        data = enc(rows, loop)
        assert dec(data, 2 * len(rows) - (len(rows) if loop is None else loop)) == rows + rows[len(rows) if loop is None else loop:], s
        open(os.path.join(OUT, s + '.bin'), 'wb').write(data)
        print('%s: %d frames, loop at %s, %d bytes' % (s, len(rows), loop, len(data)))
    for i, rows in sfx.items():
        rows = [[(v, waves.index(w), f) if c == 2 and v and v != 255 else (v, w, f) for c, (v, w, f) in enumerate(r)] for r in rows]
        if i in (2, 3, 4):  # an engine: its wave only (music.s engine plays it)
            sfx[i] = rows[-1][2][1]
            continue
        data = enc(rows, None)
        assert dec(data, len(rows) + 1) == rows, i
        open(os.path.join(OUT, 'sfx%d.bin' % i), 'wb').write(data)
        print('sfx%d: %d frames, channels %s, %d bytes' % (i, len(rows), [c + 1 for c in range(4) if rows[0][c][0] != 255], len(data)))
    rom = open(gbrace.ROM, 'rb').read()  # per GB racer id: the wave of its engine (01:4681)
    open(os.path.join(OUT, 'engines.bin'), 'wb').write(bytes(sfx[e] for e in rom[ENGINE:ENGINE + 8]))
    open(os.path.join(OUT, 'waves.bin'), 'wb').write(b''.join(waves))
    print('%d waves' % len(waves))


if __name__ == '__main__':
    main()
