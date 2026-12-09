"""Jaguar GPU/DSP disassembler: drisc.py FILE FILEBASE START LOADADDR COUNT [dsp]"""
import sys
OPS = ['add', 'addc', 'addq', 'addqt', 'sub', 'subc', 'subq', 'subqt', 'neg', 'and', 'or', 'xor', 'not', 'btst', 'bset',
       'bclr', 'mult', 'imult', 'imultn', 'resmac', 'imacn', 'div', 'abs', 'sh', 'shlq', 'shrq', 'sha', 'sharq', 'ror',
       'rorq', 'cmp', 'cmpq', 'sat8', 'sat16', 'move', 'moveq', 'moveta', 'movefa', 'movei', 'loadb', 'loadw', 'load',
       'loadp', 'load_r14', 'load_r15', 'storeb', 'storew', 'store', 'storep', 'store_r14', 'store_r15', 'move_pc',
       'jump', 'jr', 'mmult', 'mtoi', 'normi', 'nop', 'load_r14r', 'load_r15r', 'store_r14r', 'store_r15r', 'sat24', 'pack']
DSPDIFF = {42: 'addqmod', 32: 'sat16s', 33: 'sat32s', 62: 'sat24', 63: 'subqmod'}
CC = {0: '', 1: 'ne', 2: 'eq', 4: 'cc', 5: 'hi', 6: 'eq&cc', 8: 'cs', 9: 'ne&cs', 0xa: 'eq&cs', 0x14: 'pl', 0x15: 'ne&pl',
      0x16: 'eq&pl', 0x18: 'mi', 0x19: 'ne&mi', 0x1a: 'eq&mi', 0x1f: 'never'}
QIMM = {'addq', 'addqt', 'subq', 'subqt', 'shlq', 'shrq', 'sharq', 'rorq', 'cmpq', 'moveq', 'btst', 'bset', 'bclr',
        'addqmod', 'subqmod'}


def dis(d, base, start, load, n, dsp=False):
    pc = load
    off = start - base
    out = []
    while n > 0:
        w = int.from_bytes(d[off:off + 2], 'big')
        op, r1, r2 = w >> 10, (w >> 5) & 31, w & 31
        name = DSPDIFF.get(op, OPS[op]) if dsp else OPS[op]
        size = 2
        if name == 'movei':
            v = int.from_bytes(d[off + 2:off + 4], 'big') | (int.from_bytes(d[off + 4:off + 6], 'big') << 16)
            txt = 'movei #$%x,r%d' % (v, r2)
            size = 6
        elif name in ('jump', 'jr'):
            cc = CC.get(r2, '%d' % r2)
            if name == 'jr':
                o = r1 - 32 if r1 & 16 else r1
                txt = 'jr %s,$%x' % (cc, pc + 2 + 2 * o)
            else:
                txt = 'jump %s,(r%d)' % (cc, r1)
        elif name in QIMM:
            v = r1
            if name in ('addq', 'addqt', 'subq', 'subqt', 'shlq', 'shrq', 'sharq', 'rorq') and v == 0 and name not in ('shlq',):
                v = 32
            if name == 'shlq': v = 32 - r1
            if name == 'cmpq': v = r1 - 32 if r1 & 16 else r1
            txt = '%s #%d,r%d' % (name, v, r2)
        elif name in ('load_r14', 'load_r15'):
            txt = 'load (r%s+%d),r%d' % (name[-2:], r1 or 32, r2)
        elif name in ('store_r14', 'store_r15'):
            txt = 'store r%d,(r%s+%d)' % (r2, name[-2:], r1 or 32)
        elif name in ('load_r14r', 'load_r15r'):
            txt = 'load (r%s+r%d),r%d' % (name[5:8], r1, r2)
        elif name in ('store_r14r', 'store_r15r'):
            txt = 'store r%d,(r%s+r%d)' % (r2, name[6:9], r1)
        elif name.startswith('load'):
            txt = '%s (r%d),r%d' % (name, r1, r2)
        elif name.startswith('store'):
            txt = '%s r%d,(r%d)' % (name, r2, r1)
        elif name in ('neg', 'not', 'abs', 'sat8', 'sat16', 'sat24', 'resmac', 'move_pc', 'mirror', 'pack', 'sat16s', 'sat32s'):
            txt = '%s r%d' % (name, r2) if name != 'move_pc' else 'move pc,r%d' % r2
        elif name == 'nop':
            txt = 'nop'
        else:
            txt = '%s r%d,r%d' % (name, r1, r2)
        out.append('%06x: %s' % (pc, txt))
        pc += size
        off += size
        n -= 1
    return out


if __name__ == '__main__':
    a = sys.argv
    d = open(a[1], 'rb').read()
    print('\n'.join(dis(d, int(a[2], 16), int(a[3], 16), int(a[4], 16), int(a[5]), len(a) > 6)))
