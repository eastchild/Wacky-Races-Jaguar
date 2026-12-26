"""Recursive 68000 disassembler for Super Burnout modules.
rdis68.py BIN BASE OUT.asm [ENTRY ...]   (hex addresses; default entry = BASE)
Follows bra/bsr/bcc/dbcc/jmp/jsr with absolute or PC-relative targets. Writes a listing with
labels, unreached bytes as dc.b blocks, and xref comments."""
import sys, re, capstone

md = capstone.Cs(capstone.CS_ARCH_M68K, capstone.CS_MODE_BIG_ENDIAN | capstone.CS_MODE_M68K_000)
TGT = re.compile(r'\$([0-9a-f]+)')
STOP = {'rts', 'rte', 'jmp', 'bra', 'bra.b', 'bra.w', 'rtr', 'illegal'}


def decode(d, base, pc):
    o = pc - base
    ins = list(md.disasm(d[o:o + 12], pc, 1))
    return ins[0] if ins else None


def run(d, base, entries):
    code, xref, todo = {}, {}, list(entries)
    end = base + len(d)
    while todo:
        pc = todo.pop()
        while base <= pc < end and pc not in code:
            i = decode(d, base, pc)
            if i is None:
                break
            code[pc] = i
            m = i.mnemonic
            tg = None
            if (m[0] == 'b' and not m.startswith(('btst', 'bset', 'bclr', 'bchg'))) or m.startswith('db'):
                tg = int(TGT.findall(i.op_str)[-1], 16)
            elif m in ('jmp', 'jsr') and re.fullmatch(r'\$[0-9a-f]+\.[lw]', i.op_str):
                tg = int(i.op_str[1:-2], 16)
            if tg is not None:
                    xref.setdefault(tg, []).append(pc)
                    if base <= tg < end:
                        todo.append(tg)
            if m in STOP or m.startswith(('bra', 'jmp')):
                break
            pc += i.size
    return code, xref


def disasm(d, base, entries, heur=None):
    """-> (code {pc: insn}, xref, entries): run() from entries, then (heur = (LO, HI)) also from the
    address after every flow stop inside [LO, HI) until nothing new."""
    entries = list(entries)
    code, xref = run(d, base, entries)
    while heur:
        new = []
        for pc, i in code.items():
            n = pc + i.size
            if heur[0] <= n < heur[1] and n not in code and (i.mnemonic in STOP or i.mnemonic.startswith(('bra', 'jmp'))):
                while n < heur[1] and d[n - base:n - base + 2] in (b'\x00\x00', b'\x4e\x71'):
                    n += 2  # padding
                if n not in code and decode(d, base, n):
                    new.append(n)
        if not new:
            break
        entries += new
        code, xref = run(d, base, entries)
    return code, xref, entries


def main():
    a = sys.argv
    d = open(a[1], 'rb').read()
    base = int(a[2], 16)
    heur = None
    if '--heur' in a:  # --heur LO HI: also seed the address after every flow stop inside [LO,HI)
        k = a.index('--heur')
        heur = int(a[k + 1], 16), int(a[k + 2], 16)
        del a[k:k + 3]
    code, xref, entries = disasm(d, base, [int(x, 16) for x in a[4:]] or [base], heur)
    out = []
    pc, end = base, base + len(d)
    while pc < end:
        if pc in xref or pc in entries:
            out.append('L_%06x:%s' % (pc, ('  ; xref ' + ' '.join('%x' % x for x in xref.get(pc, [])[:8])) if pc in xref else ''))
        if pc in code:
            i = code[pc]
            out.append('  %06x: %-20s %s %s' % (pc, i.bytes.hex(), i.mnemonic, i.op_str))
            pc += i.size
        else:
            n = pc
            while n < end and n not in code and (n == pc or n not in xref) and n - pc < 16:
                n += 1
            out.append('  %06x: dc.b %s' % (pc, d[pc - base:n - base].hex()))
            pc = n
    open(a[3], 'w').write('\n'.join(out) + '\n')
    print('instructions', len(code), 'code bytes', sum(i.size for i in code.values()))


if __name__ == '__main__':
    main()
