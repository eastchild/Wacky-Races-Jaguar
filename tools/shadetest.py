"""shadetest.py [road.s]: checks road.s shade (New York / Michigan, run in Unicorn, MC68000) against its spec:
the words of the DEPTHJ entries (and half entries) from the camera, at every wrap: grid (distance < 0), tile, band
period, lap end (+ Burnout's look-ahead copy). Exit 1 on a difference. After build.py (build/road.json)."""
import json, os, random, re, struct, subprocess, sys
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_MEM_WRITE
from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_SR, UC_CPU_M68K_M68000

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RMAC = os.path.join(os.environ.get('JAGSTUDIO', r'D:\source_codes\jagstudio'), 'buildfiles', 'bin', 'rmac.exe')
CODE, TAB, BLOB, DIST, TRACK, GROUND, STOP = 0x1000, 0x4000, 0x800000, 0x5000, 0x20000, 0x60000, 0x6000
src = open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'src', 'road.s')).read()
body = re.search(r'^shade:.*?^\trts\n', src, re.S | re.M).group(0) + ''.join(re.search(r'^%s:.*?^\trts\n' % x, src, re.S | re.M).group(0) for x in ('cp2', 'cp4', 'sidx'))
s, o = (os.path.join(ROOT, 'build', 'shadetest' + x) for x in ('.s', '.bin'))
open(s, 'w').write('\t.68000\n\t.org $%x\n' % CODE + ''.join('%s\tequ\t$%x\n' % x for x in (
    ('DEPTHS', TAB), ('DIST', DIST), ('TRACK', TRACK), ('GROUNDRAM', GROUND))) + body)
if os.path.exists(o):
    os.remove(o)
r = subprocess.run([RMAC, '-fr', '-o', o, s], capture_output=True, text=True)
if not os.path.exists(o):
    sys.exit(r.stdout + r.stderr)
code = open(o, 'rb').read()
bad = tot = 0
for k, dp in enumerate(json.load(open(os.path.join(ROOT, 'build', 'road.json')))['depth']):
    if not dp:
        continue
    P, n, base, nh, gnd = dp
    J = len(base)
    assert len(gnd) == 2 * J * 64
    u = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    u.ctl_set_cpu_model(UC_CPU_M68K_M68000)
    u.mem_map(0, 0x100000)
    u.mem_map(BLOB, 0x100000)
    u.mem_write(CODE, code)
    u.mem_write(TAB, struct.pack('>I', BLOB))
    # as patches/50_road.py
    u.mem_write(BLOB, struct.pack('>4H%dH' % (P * J + len(gnd)), P, n, J, nh, *(b + (q + i) % P for q in range(P) for i, b in enumerate(base)),
                                  *(gnd[64 * i + (q + i & 63)] for q in range(64) for i in range(2 * J))))
    got = {}
    u.hook_add(UC_HOOK_MEM_WRITE, lambda u, t, a, sz, v, d: a >= TRACK and got.update((a + i, (v >> 8 * (sz - 2 - i)) & 0xffff) for i in range(0, sz, 2)))
    rnd = random.Random(1)
    cams = {*range(-600, 300), *range(2 * n - 600, 2 * n + 40), *(rnd.randrange(2 * n) for _ in range(500))}
    for h0 in sorted(cams):  # the camera's half entry
        d, want = h0 * 16 + rnd.randrange(16), {}
        e0 = (d >> 5) % n
        for i in range(J):
            e = e0 + i
            for x in {e, e - n} if e >= n else {e}:
                want[TRACK + 4 * x] = base[i] + e % n % P
        for i in range(2 * J):
            h = h0 + i
            if h >= nh:
                break
            want[GROUND + 2 * (h & 0xffff)] = gnd[64 * i + (h & 63)]
        got.clear()
        u.mem_write(DIST, struct.pack('>i', d))
        u.reg_write(UC_M68K_REG_SR, 0x2700)
        u.reg_write(UC_M68K_REG_A7, 0x7ffc)
        u.mem_write(0x7ffc, struct.pack('>I', STOP))
        u.emu_start(CODE, STOP, count=200000)
        tot += 1
        if got != want:
            bad += 1
            if bad < 4:
                print('course', k, 'half entry', h0, 'words', len(got), 'for', len(want), [(hex(a), got.get(a), want.get(a)) for a in sorted({*got, *want}) if got.get(a) != want.get(a)][:3])
    print('course', k, 'P', P, 'entries', n, 'JN', J, 'NH', nh)
print(tot, 'positions,', bad, 'wrong')
sys.exit(bad > 0 or not tot)
