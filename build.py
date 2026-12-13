"""Wacky Races on the Super Burnout engine: ROM builder.

Takes the original Super Burnout cart, unpacks its overlay modules, applies our patches, then fills
the cart extension from $A00000: first the patches' data blobs (cart(), addresses known while
patching), then the patched modules PACKED like the original ones (`--raw`: stored raw, negative size
header, for JagMCP whose GPU unpacks slowly); the boot loop's module pointers are redirected there.
Output: build/wacky.j64 (6 MB) and output/Wacky Races (Jaguar - Burnout engine).j64.
GB-derived assets (build/car*, build/gb*: PyBoy) are made on the first build and remade when their tool changes."""
import os, struct, sys, hashlib

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sbunpack

ORIG = os.environ.get('BURNOUT_ROM', os.path.join(ROOT, '..', 'Super Burnout (World).j64'))
ORIG_SHA1 = '9a58bc0c8843fd00a2871c01b91fec206408bf80'
CART = 0x800000
CART_SIZE = 0x600000  # 6 MB: the whole ROM1 space ($800000-$DFFFFF); 4 MB until 2026-12-02
EXT = 0xA00000          # free cart space for our data
BOOT = (0x99416c, 0x994784)  # boot/main loop code (module pointers live here)
MODULES = [0x994784, 0x994e08, 0x99e4b0, 0x9d02c0, 0x9dd9b0, 0x9e11cc, 0x9ea89c, 0x9ed678]


def load_modules(rom):
    os.makedirs(os.path.join(ROOT, 'build', 'mods'), exist_ok=True)
    mods = {}
    for a in MODULES:
        p = os.path.join(ROOT, 'build', 'mods', 'm%06x.bin' % a)
        if not os.path.exists(p):
            open(p, 'wb').write(sbunpack.unpack(rom, a)[0])
        mods[a] = bytearray(open(p, 'rb').read())
    return mods


RMAC = os.path.join(os.environ.get('JAGSTUDIO', r'D:\source_codes\jagstudio'), 'buildfiles', 'bin', 'rmac.exe')


def asm(src, **defs):
    """Assemble src/<src> (68000, .org inside) to raw bytes with rmac -fr."""
    import subprocess
    out = os.path.join(ROOT, 'build', os.path.basename(src) + '.bin')
    cmd = [RMAC, '-fr', '-i' + os.path.join(ROOT, 'src'), '-o', out] + ['-d%s=%d' % kv for kv in defs.items()] + [os.path.join(ROOT, 'src', src)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        sys.exit('rmac failed:\n' + r.stdout + r.stderr)
    return open(out, 'rb').read()


def put(mod, addr, data):
    """Write data into a module image at RAM address addr (modules run at $8000), growing it if needed."""
    o = addr - 0x8000
    if o + len(data) > len(mod):
        mod.extend(b'\0' * (o + len(data) - len(mod)))
    mod[o:o + len(data)] = data


BLOBS = []  # (cart address, data) added by patches with cart()
BLOB0 = EXT  # blobs from here, the patched modules after them


def cart(data):
    """Store data in the cartridge; returns its cart address (long-aligned)."""
    a = BLOBS[-1][0] + len(BLOBS[-1][1]) if BLOBS else BLOB0
    a = (a + 7) & ~7
    assert a + len(data) <= CART + CART_SIZE, 'cartridge full'
    BLOBS.append((a, bytes(data)))
    return a


def patch_modules(mods, rom):
    """Apply patches/*.py in name order: each defines apply(mods); asm/put/cart/ROOT/RACERS and
    ORIG_ROM (the original Super Burnout cart) are provided."""
    pdir = os.path.join(ROOT, 'patches')
    for name in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
        if name.endswith('.py') and not name.startswith('_'):
            ns = {'__name__': name[:-3], '__file__': os.path.join(pdir, name), 'asm': asm, 'put': put,
                  'cart': cart, 'ROOT': ROOT, 'RACERS': RACERS, 'RBASE': RBASE, 'ORIG_ROM': rom}
            exec(compile(open(os.path.join(pdir, name)).read(), name, 'exec'), ns)
            ns['apply'](mods)


RACERS = 8  # the GB's 8 cars (Burnout races 7 bikes: 90_racers.py makes it 8)
# the racer structs ($a4 bytes each): Burnout's $6ba0c (7, then other data) moved by 90_racers.py to
# room for 8 in the old objects file area ($b0426: its first 16 bytes are the night loops')
RBASE = 0xb0440


def stale(out, *tools):
    """build/<out> missing or older than one of tools/<tools>."""
    o = os.path.join(ROOT, 'build', out)
    return not os.path.exists(o) or any(os.path.getmtime(os.path.join(ROOT, 'tools', t)) > os.path.getmtime(o) for t in tools)


def gb_assets():
    """GB race states, car poses of the racers, courses, roadside objects and panoramas (tools/): made
    when missing or older than their tool (shortcut: a change in a shared module such as gbrace.py does
    not remake the others' outputs; delete them)."""
    import subprocess
    for r in range(8):  # the 8 GB cars
        if stale(os.path.join('car%s' % (r or ''), 'r4b.png'), 'gbrace.py', 'gbcar.py'):
            for t in ('gbrace.py', 'gbcar.py'):
                subprocess.run([sys.executable, os.path.join(ROOT, 'tools', t), str(r)], check=True)
    for out, t in (('gbtrack/arcade8.bin', 'gbtracks.py'), ('gbground/ramp8.json', 'gbground.py'),
                   ('gbscene/pan8.png', 'gbscenery.py'), ('gbhud/hud.json', 'gbhud.py'),
                   ('gbpodium/bg.png', 'gbpodium.py'), ('gbcount/count.json', 'gbcount.py'),
                   ('gbroadpal/pal8.json', 'gbroadpal.py'), ('gbhills.json', 'gbhills.py'),
                   ('gbmusic/waves.bin', 'gbmusic.py'), ('gbitems/w.json', 'gbitems.py'),
                   ('gbpack.json', 'gbpack.py')):
        if stale(out, t):
            subprocess.run([sys.executable, os.path.join(ROOT, 'tools', t)], check=True)


def main():
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    gb_assets()
    rom = bytearray(open(ORIG, 'rb').read())
    if hashlib.sha1(rom).hexdigest() != ORIG_SHA1:
        sys.exit('%s is not Super Burnout (World) (SHA-1 %s expected)' % (ORIG, ORIG_SHA1))
    mods = load_modules(bytes(rom))
    orig = {a: bytes(m) for a, m in mods.items()}
    patch_modules(mods, bytes(rom))
    rom += b'\xff' * (CART_SIZE - len(rom))
    for a, data in BLOBS:
        rom[a - CART:a - CART + len(data)] = data
    blobs_end = BLOBS[-1][0] + len(BLOBS[-1][1]) if BLOBS else BLOB0
    at = (blobs_end + 7) & ~7
    for a in MODULES:
        if mods[a] == orig[a] and '--allraw' not in sys.argv:
            continue
        m = mods[a] + b'\0' * (-len(mods[a]) % 4)  # the raw copy moves longs
        o = at - CART
        # stored raw: JagMCP unpacks slowly (>600 frames); the race module always (its ~3 s unpack
        # = a white screen between the course card and the GB start wipe)
        if a == 0x99e4b0 or '--raw' in sys.argv or '--allraw' in sys.argv:
            m = struct.pack('>i', -len(m)) + m
        else:  # packed as the original modules (the game's GPU unpacker)
            m = sbunpack.pack(bytes(m))
        assert at + len(m) <= CART + CART_SIZE, 'cartridge full'
        rom[o:o + len(m)] = m
        assert sbunpack.unpack(bytes(rom), at)[0][:len(mods[a])] == mods[a], 'module round trip %x' % a
        # redirect every `move.l #module,(a0)+` (20fc + address) of the boot loop
        pat = b'\x20\xfc' + struct.pack('>I', a)
        b0, b1 = BOOT[0] - CART, BOOT[1] - CART
        n = 0
        i = rom.find(pat, b0, b1)
        while i >= 0:
            rom[i + 2:i + 6] = struct.pack('>I', at)
            n += 1
            i = rom.find(pat, i + 6, b1)
        assert n, 'no pointer to module %x' % a
        print('module %06x -> %06x (%d bytes, %d refs)' % (a, at, len(m), n))
        at = (at + len(m) + 7) & ~7
    # after a 1P race, always the pause-quit path (title module: gbmenu's podium), never Burnout's
    # results / record name entry: `tst.w $20b0 / beq.w $994324` -> bra.w $9943d6
    o = 0x9943be - CART
    assert rom[o:o + 8] == bytes.fromhex('4a7820b06700ff60')
    rom[o:o + 4] = bytes.fromhex('60000016')
    out = os.path.join(ROOT, 'build', 'wacky.j64')
    open(out, 'wb').write(rom)
    print(out, hashlib.sha1(rom).hexdigest()[:12], 'blobs to %06x, modules to %06x, %d KB free' % (
        blobs_end, at, (CART + CART_SIZE - at) // 1024))
    rel = os.path.join(ROOT, '..', 'output')
    if os.path.isdir(rel) and '--allraw' not in sys.argv and '--raw' not in sys.argv:
        open(os.path.join(rel, 'Wacky Races (Jaguar - Burnout engine).j64'), 'wb').write(rom)


if __name__ == '__main__':
    main()
