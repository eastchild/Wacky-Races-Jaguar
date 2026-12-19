"""GB "GHX Sound Engine v0926" (Wacky Races GBC, code $4000-$5057 of banks $20 and $21, the same
bytes) -> MC68000 source for rmac (translate(bank) -> text), position independent.

The driver is decoded from its entry points and translated instruction by instruction:
    d0.b = A   d1.w = BC   d2.w = DE   d3.w = HL   (B, D, H = high bytes, reached by ror.w #8)
    d4 = saved SR (GB flags kept across 68k instructions that clobber them), d5-d7 scratch
    a4 = the bank's image - $4000 (GB address g in $4000-$7fff at g(a4) / (a4,Dn.w))
    a5 = the driver's RAM block + $3e00 (GB WRAM g in $c000-$dfff at (g - $10000)(a5) / (a5,Dn.w))
GB flags: Z and C are the 68k CCR's (C = borrow for sub / cp as on the SM83); N / H are not used
(no daa). A backward liveness pass finds where a 68k translation would clobber a flag the GB code
still reads: those are saved / restored (merged when the GB instruction sets the other flag).
Pointer accesses with an unknown HL / DE pick the region at run time (bit 15: WRAM, else ROM);
known constants (ld hl,nn within a block) are direct. APU registers ($ff10-$ff3f, $ffff) are a
shadow in the block (src/gbapu.s: IO); every write to $ff10-$ff26 also calls apuw (d5 = register,
d0 = value), `set 7,(hl)` on NRx4 calls apuwt (a trigger, as tools/gbmusic.py logs it), and the wave
RAM copy (20:4c04-4c33) calls apuwave (DE = the 16 bytes).
GB `call` / `ret` are bsr / rts; push / pop use the 68k stack (af: A then SR)."""
import struct

BASE, END = 0x4000, 0x5058
ENTRIES = {0x4102: 'ghx_init', 0x426c: 'ghx_update', 0x405d: 'ghx_save', 0x4248: 'ghx_reset',
           0x4de1: 'ghx_sfx', 0x4225: 'ghx_on', 0x4265: 'ghx_off'}
WAVE = (0x4c04, 0x4c34)  # ld a,(de) / inc de / ld (hl+),a x 16: the wave RAM load
R8 = ['b', 'c', 'd', 'e', 'h', 'l', '(hl)', 'a']
LO = {'a': 'd0', 'c': 'd1', 'e': 'd2', 'l': 'd3'}  # low bytes of their 68k register
HI = {'b': 'd1', 'd': 'd2', 'h': 'd3'}  # high bytes
RP = {'bc': 'd1', 'de': 'd2', 'hl': 'd3'}
CC = {'nz': 'ne', 'z': 'eq', 'nc': 'cc', 'c': 'cs'}
Z, C = 'Z', 'C'
IOOFF = 0x140 - 0x3e00 - 0x10  # IO shadow: register $ffNN at IOOFF + NN (a5); gbapu.s IO = block + $140
IE = 0x170 - 0x3e00  # $ffff (interrupt enable: written, never used)


def decode(b, a):
    """-> (length, op tuple) of the instruction at GB address a."""
    o = b[a - BASE]
    n8 = b[a + 1 - BASE] if a + 1 < END + 3 else 0
    n16 = n8 | b[a + 2 - BASE] << 8
    rel = a + 2 + (n8 - 256 if n8 > 127 else n8)
    if o == 0xcb:
        x = n8
        r = R8[x & 7]
        if x < 0x40:
            return 2, (['rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', 'swap', 'srl'][x >> 3], r)
        return 2, (['bit', 'res', 'set'][(x >> 6) - 1], (x >> 3) & 7, r)
    if 0x40 <= o < 0x80 and o != 0x76:
        return 1, ('ld', R8[o >> 3 & 7], R8[o & 7])
    if 0x80 <= o < 0xc0:
        return 1, (['add', 'adc', 'sub', 'sbc', 'and', 'xor', 'or', 'cp'][o >> 3 & 7], R8[o & 7])
    t = {0x00: (1, ('nop',)), 0x02: (1, ('st', 'bc')), 0x12: (1, ('st', 'de')), 0x0a: (1, ('lda', 'bc')),
         0x1a: (1, ('lda', 'de')), 0x22: (1, ('sti',)), 0x2a: (1, ('ldi',)), 0x2f: (1, ('cpl',)),
         0x07: (1, ('rlc', 'a')), 0x0f: (1, ('rrc', 'a')),  # (rlca / rrca: Z = 0 on the SM83; asserted unused)
         0x18: (2, ('jr', None, rel)), 0x20: (2, ('jr', 'nz', rel)), 0x28: (2, ('jr', 'z', rel)),
         0x30: (2, ('jr', 'nc', rel)), 0x38: (2, ('jr', 'c', rel)),
         0xc3: (3, ('jp', None, n16)), 0xc2: (3, ('jp', 'nz', n16)), 0xca: (3, ('jp', 'z', n16)),
         0xd2: (3, ('jp', 'nc', n16)), 0xda: (3, ('jp', 'c', n16)), 0xcd: (3, ('call', n16)),
         0xc9: (1, ('ret', None)), 0xc0: (1, ('ret', 'nz')), 0xc8: (1, ('ret', 'z')),
         0xd0: (1, ('ret', 'nc')), 0xd8: (1, ('ret', 'c')),
         0xe0: (2, ('ldh_w', 0xff00 | n8)), 0xf0: (2, ('ldh_r', 0xff00 | n8)),
         0xea: (3, ('sta', n16)), 0xfa: (3, ('lda_n', n16)),
         0xc6: (2, ('add', n8)), 0xce: (2, ('adc', n8)), 0xd6: (2, ('sub', n8)), 0xe6: (2, ('and', n8)),
         0xee: (2, ('xor', n8)), 0xf6: (2, ('or', n8)), 0xfe: (2, ('cp', n8))}
    if o in t:
        return t[o]
    if o & 0xcf == 0x01:
        return 3, ('ld16', ['bc', 'de', 'hl', 'sp'][o >> 4], n16)
    if o & 0xcf == 0x03:
        return 1, ('inc16', ['bc', 'de', 'hl', 'sp'][o >> 4])
    if o & 0xcf == 0x0b:
        return 1, ('dec16', ['bc', 'de', 'hl', 'sp'][o >> 4])
    if o & 0xcf == 0x09:
        return 1, ('addhl', ['bc', 'de', 'hl', 'sp'][o >> 4])
    if o & 0xc7 == 0x04:
        return 1, ('inc', R8[o >> 3])
    if o & 0xc7 == 0x05:
        return 1, ('dec', R8[o >> 3])
    if o & 0xc7 == 0x06:
        return 2, ('ld', R8[o >> 3], n8)
    if o & 0xcf == 0xc5:
        return 1, ('push', ['bc', 'de', 'hl', 'af'][o >> 4 & 3])
    if o & 0xcf == 0xc1:
        return 1, ('pop', ['bc', 'de', 'hl', 'af'][o >> 4 & 3])
    raise ValueError('ghx68: opcode %02x at %04x' % (o, a))


def flags(op):
    """-> (GB flags read, GB flags set) of op (Z / C only)."""
    k = op[0]
    if k in ('jr', 'jp', 'ret'):
        return ({'nz': {Z}, 'z': {Z}, 'nc': {C}, 'c': {C}}.get(op[1], set()), set())
    if k in ('adc', 'sbc'):
        return {C}, {Z, C}
    if k == 'push' and op[1] == 'af':
        return {Z, C}, set()
    if k == 'pop' and op[1] == 'af':
        return set(), {Z, C}
    if k in ('add', 'sub', 'and', 'xor', 'or', 'cp', 'rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', 'swap', 'srl'):
        return ({C} if k in ('rl', 'rr') else set()), {Z, C}
    if k in ('inc', 'dec', 'bit'):
        return set(), {Z}
    if k == 'addhl':
        return set(), {C}
    return set(), set()


class T:
    def __init__(self, bank, pyboy=False):
        self.b = bank
        self.pyboy = pyboy
        self.ins = {}  # address -> (length, op)
        self.labels = set(ENTRIES)
        self.n = 0
        self.unknown_writes = []
        self.walk()

    def walk(self):
        todo = list(ENTRIES)
        while todo:
            a = todo.pop()
            while a not in self.ins:
                assert BASE <= a < END, 'ghx68: code outside the driver: %04x' % a
                ln, op = decode(self.b, a)
                self.ins[a] = (ln, op)
                k = op[0]
                if k in ('jr', 'jp'):
                    self.labels.add(op[2])
                    todo.append(op[2])
                    if op[1] is None:
                        break
                elif k == 'call':
                    self.labels.add(op[1])
                    todo.append(op[1])
                elif k == 'ret' and op[1] is None:
                    break
                a += ln
        for a in self.labels:
            assert not WAVE[0] < a < WAVE[1], 'ghx68: label inside the wave copy'
        # the wave copy: exactly ld a,(de) / inc de / ld (hl+),a x 16
        assert all(self.ins[WAVE[0] + 3 * i][1] == ('lda', 'de') for i in range(16)), 'ghx68: wave copy changed'

    def succ(self, a):
        ln, op = self.ins[a]
        k = op[0]
        s = []
        if k in ('jr', 'jp'):
            s.append(op[2])
            if op[1] is not None:
                s.append(a + ln)
        elif k == 'call':
            s.append(op[1])
        elif k == 'ret':
            s += self.rets
            if op[1] is not None:
                s.append(a + ln)
        else:
            s.append(a + ln)
        return [x for x in s if x in self.ins]

    def liveness(self):
        """live[a] = GB flags read later (before being set again) after the instruction at a."""
        self.rets = [a + self.ins[a][0] for a in self.ins if self.ins[a][1][0] == 'call']
        live_in = {a: set() for a in self.ins}
        live = {a: set() for a in self.ins}
        changed = True
        while changed:
            changed = False
            for a in sorted(self.ins, reverse=True):
                out = set()
                for s in self.succ(a):
                    out |= live_in[s]
                use, d = flags(self.ins[a][1])
                new = use | (out - d)
                if out != live[a] or new != live_in[a]:
                    live[a], live_in[a] = out, new
                    changed = True
        self.live = live

    def lab(self):
        self.n += 1
        return '.m%d' % self.n

    # ---------------------------------------------------------------- registers
    def get8(self, r, out):
        """-> operand holding r (byte); code appended to out (may use d5)."""
        if r in LO:
            return LO[r]
        if r in HI:
            out += ['move.w %s,d5' % HI[r], 'ror.w #8,d5']
            return 'd5'
        if isinstance(r, int):
            return '#$%02x' % r
        raise ValueError(r)

    def set8(self, r, src, out):
        if r in LO:
            out.append('move.b %s,%s' % (src, LO[r]))
        else:
            p = HI[r]
            if src == p:
                out.append('move.b %s,d5' % src)
                src = 'd5'
            out += ['ror.w #8,%s' % p, 'move.b %s,%s' % (src, p), 'ror.w #8,%s' % p]

    # ---------------------------------------------------------------- memory
    def region(self, g):
        if BASE <= g < 0x8000:
            return 'rom'
        if 0xc000 <= g < 0xe000:
            return 'ram'
        if 0xff10 <= g < 0xff40 or g == 0xffff:
            return 'io'
        raise ValueError('ghx68: GB address %04x' % g)

    def io(self, g):
        return '%d(a5)' % (IE if g == 0xffff else IOOFF + (g & 0xff))

    def rd(self, p, known, dst, out):
        """byte at the GB address in 68k register p (constant known or None) -> dst."""
        if known is not None:
            rg = self.region(known)
            src = {'rom': '$%04x(a4)' % known, 'ram': '%d(a5)' % (known - 0x10000)}.get(rg) or self.io(known)
            out.append('move.b %s,%s' % (src, dst))
            return
        r, n = self.lab(), self.lab()
        out += ['tst.w %s' % p, 'bmi.s %s' % r, 'move.b (a4,%s.w),%s' % (p, dst), 'bra.s %s' % n,
                '%s: move.b (a5,%s.w),%s' % (r, p, dst), '%s:' % n]

    def wr(self, p, known, src, out, a):
        if known is not None:
            rg = self.region(known)
            assert rg != 'rom', 'ghx68: write to ROM at %04x' % a
            if rg == 'ram':
                out.append('move.b %s,%d(a5)' % (src, known - 0x10000))
            else:
                self.iow(known, src, out)
            return
        self.unknown_writes.append(a)  # (assumed WRAM: checked by tools/ghxtest.py)
        out.append('move.b %s,(a5,%s.w)' % (src, p))

    def iow(self, g, src, out):
        assert src == 'd0', 'ghx68: APU write of %s' % src  # (the driver only writes A there)
        out.append('move.b d0,%s' % self.io(g))
        if 0xff10 <= g <= 0xff26:
            out += ['moveq #$%02x,d5' % (g & 0xff), 'bsr apuw']

    # ---------------------------------------------------------------- one instruction
    def one(self, a, k_hl, k_de):
        """68k lines for the instruction at a; k_hl / k_de: known constants (or None)."""
        ln, op = self.ins[a]
        k = op[0]
        o = []
        if k == 'nop':
            pass
        elif k == 'ld':
            dst, src = op[1], op[2]
            if src == '(hl)':
                self.rd('d3', k_hl, 'd5' if dst != 'a' else 'd0', o)
                if dst != 'a':
                    self.set8(dst, 'd5', o)
            elif dst == '(hl)':
                s = self.get8(src, o)
                self.wr('d3', k_hl, s, o, a)
            else:
                self.set8(dst, self.get8(src, o), o)
        elif k == 'ld16':
            assert op[1] != 'sp'
            o.append('move.w #$%04x,%s' % (op[2], RP[op[1]]))
        elif k in ('lda', 'ldi'):
            p = 'de' if k == 'lda' and op[1] == 'de' else 'bc' if k == 'lda' else 'hl'
            self.rd(RP[p], {'hl': k_hl, 'de': k_de}.get(p), 'd0', o)
            if k == 'ldi':
                o.append('addq.w #1,d3')
        elif k in ('st', 'sti'):
            p = op[1] if k == 'st' else 'hl'
            self.wr(RP[p], {'hl': k_hl, 'de': k_de}.get(p), 'd0', o, a)
            if k == 'sti':
                o.append('addq.w #1,d3')
        elif k == 'lda_n':
            self.rd(None, op[1], 'd0', o)
        elif k == 'sta':
            self.wr(None, op[1], 'd0', o, a)
        elif k == 'ldh_w':
            self.iow(op[1], 'd0', o)
        elif k == 'ldh_r':
            if self.pyboy and op[1] != 0xffff:  # tools/ghxtest.py: PyBoy (sound off) reads the APU as 0
                o.append('moveq #0,d0')
            else:  # the GB reads NRx2 back as written (the driver keeps their low nibble)
                o.append('move.b %s,d0' % self.io(op[1]))
        elif k in ('add', 'adc', 'sub', 'and', 'xor', 'or', 'cp'):
            r = op[1]
            if r == '(hl)':
                self.rd('d3', k_hl, 'd5', o)
                s = 'd5'
            else:
                s = self.get8(r, o)
            if k == 'xor' and r == 'a':
                o.append('moveq #0,d0')
            elif k == 'or' and r == 'a':
                o.append('tst.b d0')
            elif k == 'adc':
                if s.startswith('#'):
                    o += ['move.b %s,d5' % s, 'addx.b d5,d0']
                else:
                    o.append('addx.b %s,d0' % s)
                self.adc_sites.append(a)
            else:
                m = {'add': 'add', 'sub': 'sub', 'and': 'and', 'xor': 'eor', 'or': 'or', 'cp': 'cmp'}[k]
                if m == 'eor' and not s.startswith('#'):
                    o.append('eor.b %s,d0' % s)
                else:
                    o.append('%s.b %s,d0' % (m, s))
        elif k in ('inc', 'dec'):
            r = op[1]
            q = 'addq' if k == 'inc' else 'subq'
            if r in LO:
                o.append('%s.b #1,%s' % (q, LO[r]))
            elif r in HI:
                p = HI[r]
                o += ['%s.w #$100,%s' % ('add' if k == 'inc' else 'sub', p), 'move.w %s,d5' % p, 'and.w #$ff00,d5']
            else:  # (hl)
                if k_hl is not None:
                    assert self.region(k_hl) == 'ram'
                    o.append('%s.b #1,%d(a5)' % (q, k_hl - 0x10000))
                else:
                    self.unknown_writes.append(a)
                    o.append('%s.b #1,(a5,d3.w)' % q)
        elif k in ('inc16', 'dec16'):
            assert op[1] != 'sp'
            o.append('%s.w #1,%s' % ('addq' if k == 'inc16' else 'subq', RP[op[1]]))
        elif k == 'addhl':
            o.append('add.w %s,d3' % RP[op[1]])
        elif k == 'cpl':
            o.append('not.b d0')
        elif k in ('rlc', 'rrc', 'srl', 'swap', 'sla', 'sra', 'rl', 'rr'):
            r = op[1]
            assert r in LO, 'ghx68: %s %s at %04x' % (k, r, a)
            assert self.b[a - BASE] == 0xcb, 'ghx68: rlca / rrca at %04x (Z differs)' % a
            m = {'rlc': 'rol.b #1', 'rrc': 'ror.b #1', 'srl': 'lsr.b #1', 'swap': 'ror.b #4', 'sla': 'lsl.b #1',
                 'sra': 'asr.b #1'}.get(k)
            assert m, 'ghx68: %s at %04x' % (k, a)
            o.append('%s,%s' % (m, LO[r]))
            if k == 'swap':
                self.swap_sites.append(a)
        elif k == 'bit':
            r = op[2]
            if r == '(hl)':
                self.rd('d3', k_hl, 'd5', o)
                s = 'd5'
            else:
                s = self.get8(r, o)
            o.append('btst #%d,%s' % (op[1], s))
        elif k in ('res', 'set'):
            r = op[2]
            m = 'bclr' if k == 'res' else 'bset'
            if r == '(hl)':
                assert k == 'set' and op[1] == 7 and k_hl is not None and 0xff14 <= k_hl <= 0xff23 and (k_hl - 0xff14) % 5 == 0, \
                    'ghx68: %s (hl) at %04x' % (k, a)
                o += ['bset #7,%s' % self.io(k_hl), 'moveq #$%02x,d5' % (k_hl & 0xff), 'bsr apuwt']
            elif r in LO:
                o.append('%s #%d,%s' % (m, op[1], LO[r]))
            else:
                o.append('%s #%d,%s' % (m, op[1] + 8, HI[r]))
        elif k in ('jr', 'jp'):
            t = 'g_%04x' % op[2]
            o.append(('b%s %s' % (CC[op[1]], t)) if op[1] else 'bra %s' % t)
        elif k == 'call':
            o.append('bsr g_%04x' % op[1])
        elif k == 'ret':
            if op[1]:
                o.append('b%s ghx_rts' % CC[op[1]])
            else:
                o.append('rts')
        elif k == 'push':
            if op[1] == 'af':  # (SR saved first: the move to the stack changes it; translate restores it)
                o += ['move sr,d4', 'move.w d0,-(sp)', 'move.w d4,-(sp)']
            else:
                o.append('move.w %s,-(sp)' % RP[op[1]])
        elif k == 'pop':
            if op[1] == 'af':
                o += ['move.w (sp)+,d5', 'move.w (sp)+,d0', 'move d5,ccr']
            else:
                o.append('move.w (sp)+,%s' % RP[op[1]])
        else:
            raise ValueError('ghx68: %s at %04x' % (k, a))
        return o

    def clob(self, op, lines):
        """GB flags (Z / C) the 68k lines may change."""
        k = op[0]
        if k in ('jr', 'jp', 'call', 'ret', 'nop'):
            return set()
        if k == 'bit' and op[2] != '(hl)' and op[2] in LO:
            return {Z}  # btst alone
        return {Z, C} if lines else set()

    def translate(self):
        self.liveness()
        self.adc_sites, self.swap_sites = [], []
        out = []
        k_hl = k_de = None
        a = None
        for a in sorted(self.ins):
            ln, op = self.ins[a]
            if a in self.labels:
                k_hl = k_de = None
                out.append('g_%04x:' % a)
                if a in ENTRIES:
                    out.append('%s:' % ENTRIES[a])
            if WAVE[0] <= a < WAVE[1]:
                assert not self.live[a], 'ghx68: flags live across the wave copy'
                if a == WAVE[0]:
                    out += ['\tbsr apuwave\t\t; 20:4c04-4c33: the wave RAM copy']
                    k_hl = (k_hl + 16) if k_hl is not None else None
                continue
            lines = self.one(a, k_hl, k_de)
            use, d = flags(op)
            keep = self.live[a] & self.clob(op, lines) - d
            if keep and op == ('push', 'af'):
                lines = lines + ['move d4,ccr']  # (d4 = SR already)
            elif keep and lines:
                if not d:
                    lines = ['move sr,d4'] + lines + ['move d4,ccr']
                else:  # new flags of d, the old ones of keep: new ^ ((new ^ old) & keepmask)
                    mask = (4 if Z in keep else 0) | (0x11 if C in keep else 0)
                    lines = ['move sr,d4'] + lines + ['move sr,d6', 'move.w d6,d7', 'eor.w d4,d7',
                                                      'and.w #$%02x,d7' % mask, 'eor.w d7,d6', 'move d6,ccr']
            for x in lines:
                out.append(x if x.endswith(':') or ': ' in x else '\t' + x)
            # constants of HL / DE (within a block)
            k = op[0]
            if k == 'ld16' and op[1] in ('hl', 'de'):
                if op[1] == 'hl':
                    k_hl = op[2]
                else:
                    k_de = op[2]
            elif k in ('ldi', 'sti') or (k == 'inc16' and op[1] == 'hl'):
                k_hl = k_hl + 1 if k_hl is not None else None
            elif (k == 'inc16' and op[1] == 'de'):
                k_de = k_de + 1 if k_de is not None else None
            elif (k == 'ld' and op[1] in ('h', 'l')) or k in ('addhl', 'pop', 'dec16', 'call') or \
                    (k in ('inc', 'dec') and op[1] in ('h', 'l')) or (k in ('res', 'set') and op[2] in ('h', 'l')):
                if k != 'dec16' or op[1] == 'hl':
                    k_hl = None
                if k in ('pop', 'call', 'dec16') and (k != 'dec16' or op[1] == 'de'):
                    k_de = None
            if (k == 'ld' and op[1] in ('d', 'e')) or (k in ('inc', 'dec') and op[1] in ('d', 'e')):
                k_de = None
            if k in ('jr', 'jp', 'ret') and op[1] is None:
                k_hl = k_de = None
        # adc reads the carry in X: the add before it, and nothing between that changes X
        for a in self.adc_sites:
            p = max(x for x in self.ins if x < a)
            back = [p]
            while self.ins[back[-1]][1][0] in ('ld', 'lda_n', 'sta') and back[-1] not in self.labels:  # (move.b / ror: X kept)
                back.append(max(x for x in self.ins if x < back[-1]))
            assert self.ins[back[-1]][1][0] == 'add', 'ghx68: adc at %04x without its add' % a
        for a in self.swap_sites:  # swap: C = 0 on the SM83, not on ror.b #4
            assert C not in self.live[a], 'ghx68: swap carry read at %04x' % a
        return '\n'.join(out) + '\nghx_rts:\trts\n'


def translate(bank, pyboy=False):
    """bank: the 16 KB of GB bank $20 or $21 (GB $4000-$7fff) -> 68k source (labels g_XXXX)."""
    t = T(bank, pyboy)
    return t.translate(), t


def source(bank, pyboy=False):
    """-> the whole file for rmac (-i src): src/gbapu.s (interface, APU model) then the driver."""
    return '\t.68000\n\t.org\t0\n\t.include\t"gbapu.s"\n' + translate(bank, pyboy)[0]


if __name__ == '__main__':
    import sys
    rom = open(sys.argv[1], 'rb').read()
    bank = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x20
    src, t = translate(rom[bank * 0x4000:(bank + 1) * 0x4000])
    print(src)
    print('; %d instructions, %d unknown-pointer writes' % (len(t.ins), len(t.unknown_writes)), file=sys.stderr)
