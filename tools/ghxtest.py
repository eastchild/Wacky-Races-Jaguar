"""ghxtest.py: checks the 68000 GHX driver (tools/ghx68.py + src/gbapu.s) against the GB, every tune
of tools/gbmusic.py (the 9 race songs, the 6 menu songs, the 6 jingles), run in Unicorn (MC68000)
from the state gbmusic starts them in (the title screen's WRAM and APU registers):
1. its APU writes = those PyBoy logs (gbmusic.log_all()), in order (the frames are not compared:
   PyBoy's ticks split the driver's updates). Built with ghx68's pyboy readback (PyBoy reads NRx2
   as 0; the cart's build reads them back as written, as the GB does).
2. its APU model's channels (gbapu.s apuframe) = gbmusic.sim() of its own writes, frame by frame.
Also checked: no write outside the RAM block / stack. Reported: wave RAMs loaded that are not in waves.bin
(the menu tunes sweep it while the channel is off: never heard, or 2. fails). Exit 1 on a failure."""
import os, re, struct, subprocess, sys
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.m68k_const import UC_M68K_REG_A4, UC_M68K_REG_A5, UC_M68K_REG_A1, UC_M68K_REG_A7, UC_M68K_REG_D0, \
    UC_M68K_REG_D2, UC_M68K_REG_D5, UC_M68K_REG_SR, UC_CPU_M68K_M68000

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ghx68, gbmusic, gbrace

CODE, BANK, WAVES, BLOCK, STACK, OUT, STOP = 0x800000, 0x900000, 0x910000, 0x10000, 0x8000, 0x20000, 0x7ff000
RMAC = os.path.join(os.environ.get('JAGSTUDIO', r'D:\source_codes\jagstudio'), 'buildfiles', 'bin', 'rmac.exe')


def build(bank, nw, pyboy=True):
    """-> (code, {label: offset}) of the driver for this GB bank."""
    d = os.path.join(ROOT, 'build')
    src, out, lst = (os.path.join(d, 'ghxtest' + x) for x in ('.s', '.bin', '.lst'))
    open(src, 'w').write(ghx68.source(bank, pyboy))
    r = subprocess.run([RMAC, '-fr', '-i' + os.path.join(ROOT, 'src'), '-o', out, '-l*' + lst, '-dWAVES=%d' % WAVES,
                        '-dNW=%d' % nw, src], capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        sys.exit('rmac failed:\n' + r.stdout + r.stderr)
    sym, pend = {}, []
    for l in open(lst).read().splitlines():
        m = re.match(r'\s*\d+\s+([0-9A-F]{8})\s', l)
        lab = re.search(r'\s(\w+):', l)
        if lab and not m:
            pend.append(lab.group(1))
        if m:
            for x in pend + ([lab.group(1)] if lab else []):
                sym[x] = int(m.group(1), 16)
            pend = []
    return open(out, 'rb').read(), sym


class Cpu:
    def __init__(self, code, sym, bank, waves):
        u = self.u = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        u.ctl_set_cpu_model(UC_CPU_M68K_M68000)
        u.mem_map(0, 0x100000)
        u.mem_map(0x7ff000, 0x1000)
        u.mem_map(CODE, 0x200000)
        u.mem_write(CODE, code)
        u.mem_write(BANK, bank)
        u.mem_write(WAVES, waves)
        u.mem_write(STOP, b'\x4e\x71' * 4)
        self.bad, self.ev, self.f = [], [], 0
        u.hook_add(UC_HOOK_MEM_WRITE, self.wr)
        self.at = {CODE + sym[k]: k for k in ('apuw', 'apuwt', 'apuwave')}
        for a in self.at:
            u.hook_add(UC_HOOK_CODE, self.apu, begin=a, end=a)

    def wr(self, u, access, addr, size, value, user):
        if not (BLOCK <= addr < BLOCK + 512 or STACK - 0x400 <= addr < STACK or OUT <= addr < OUT + 16):
            self.bad.append((hex(addr), size))

    def apu(self, u, addr, size, user):  # the events as gbmusic.log_all() logs them
        k, r = self.at[addr], u.reg_read(UC_M68K_REG_D5) & 255
        if k == 'apuw':
            self.ev.append((self.f, r, u.reg_read(UC_M68K_REG_D0) & 255))
        elif k == 'apuwt':
            self.ev.append((self.f, r, 0x100))
        else:
            de = u.reg_read(UC_M68K_REG_D2) & 0xffff
            self.ev.append((self.f, 0x30, bytes(u.mem_read(BANK + de - 0x4000, 16))))

    def call(self, entry, d0=0):
        u = self.u
        u.reg_write(UC_M68K_REG_SR, 0x2700)
        u.reg_write(UC_M68K_REG_A4, BANK - 0x4000)
        u.reg_write(UC_M68K_REG_A5, BLOCK + 0x3e00)
        u.reg_write(UC_M68K_REG_A1, OUT)
        u.reg_write(UC_M68K_REG_D0, d0)
        u.mem_write(STACK - 4, struct.pack('>I', STOP))
        u.reg_write(UC_M68K_REG_A7, STACK - 4)
        u.emu_start(CODE + entry, STOP, count=2000000)

    def row(self):
        v = struct.unpack('>4I', bytes(self.u.mem_read(OUT, 16)))
        return [(x >> 16 & 255, x >> 11 & 31, x & 0x7ff) if x else (0, 0, 0) for x in v]

    def ram(self, g, val=None):
        a = BLOCK + g - 0xc200
        if val is None:
            return self.u.mem_read(a, 1)[0]
        self.u.mem_write(a, bytes([val]))


def main():
    rom = open(gbrace.ROM, 'rb').read()
    waves = open(os.path.join(ROOT, 'build', 'gbmusic', 'waves.bin'), 'rb').read()
    wl = [waves[i:i + 16] for i in range(0, len(waves), 16)]
    p = gbrace.boot()
    p.tick(3800, False)  # = gbmusic.log_all(): WRAM $c200-$c33f, APU registers $ff10-$ff3f
    title = bytes(p.memory[0xc200 + i] for i in range(0x140)) + bytes(p.memory[0xff10 + i] for i in range(0x30))
    p.stop(False)
    print('logging the GB (PyBoy)...')
    logs = gbmusic.log_all()
    cpus, fails = {}, 0
    for bank, s, name in gbmusic.TUNES:
        if bank not in cpus:
            b = rom[bank * 0x4000:(bank + 1) * 0x4000]
            cpus[bank] = Cpu(*build(b, len(wl)), b, waves)
        cpu = cpus[bank]
        ev, _, n, _ = logs[name]
        cpu.call(12)  # reset
        cpu.u.mem_write(BLOCK, title)
        if name.startswith('jingle'):  # as gbmusic logs them: a tune saved (song 13)
            cpu.ram(0xc339, 0xff)
            cpu.ram(0xc31c, 13)
        cpu.ev, cpu.bad, rows = [], [], []
        for f in range(1, n):  # the GB's first frame: init then the update
            cpu.f = f
            if f == 1:
                cpu.call(0, s)
            cpu.call(4)
            rows.append(cpu.row())
        ref = [e[1:] for e in ev if e[0] < n - 2]  # (PyBoy's last frames: maybe split)
        for i in range(len(ref) - 1):  # PyBoy logs the wave at 4bfe, before the routine's NR30 = 0
            if ref[i][0] == 0x30 and ref[i + 1] == (0x1a, 0):
                ref[i], ref[i + 1] = ref[i + 1], ref[i]
        ours = [e[1:] for e in cpu.ev]
        d = next((i for i in range(min(len(ref), len(ours))) if ref[i] != ours[i]), None)
        if d is None and len(ours) < len(ref):
            d = len(ours)
        sim = gbmusic.sim(cpu.ev, n)[1:]
        sim = [[(v, wl.index(w) if w in wl else -1, f) if c == 2 and v else (v, w, f) for c, (v, w, f) in enumerate(r)]
               for r in sim]
        dr = next((f for f in range(len(rows)) if rows[f] != sim[f]), None)
        wm = cpu.ram(0xc200 + 0x176) << 8 | cpu.ram(0xc200 + 0x177)
        ok = d is None and dr is None and not cpu.bad
        fails += not ok
        print('%-9s %s: %d writes, %d frames%s%s%s%s' % (
            name, 'OK' if ok else 'FAIL', len(ref), len(rows),
            '' if d is None else ', write %d differs: ours %s GB %s' % (d, ours[d:d + 3], ref[d:d + 3]),
            '' if dr is None else ', frame %d differs: ours %s sim %s' % (dr, rows[dr], sim[dr]),
            ', %d unheard wave loads' % wm if wm else '', ', writes outside the block: %s' % cpu.bad[:3] if cpu.bad else ''))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
