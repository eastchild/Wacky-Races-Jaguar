"""Render the GB sprite layer (OAM + VRAM + CGB OBJ palettes) of a PyBoy state, at frame ends.
gbsprites.py STATE N [keys]  -> build/spr/f%03d.png (sprites only, magenta = transparent)
keys: 'left'/'right' held during the run."""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbrace

MAGENTA = (255, 0, 255)


def obj_palettes(p):
    m = p.memory
    old = m[0xFF6A]
    pal = []
    for i in range(64):
        m[0xFF6A] = i  # no auto-increment
        pal.append(m[0xFF6B])
    m[0xFF6A] = old & 0xBF
    cols = []
    for k in range(8):
        c = []
        for j in range(4):
            v = pal[k * 8 + j * 2] | (pal[k * 8 + j * 2 + 1] << 8)
            c.append(((v & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, ((v >> 10) & 31) * 255 // 31))
        cols.append(c)
    return cols


def vram(p, bank):
    return bytes(p.memory[bank, 0x8000:0x9FFF]) + bytes([p.memory[bank, 0x9FFF]])


def render(p, pal=None):
    """pal: draw only the sprites using that OBJ palette (the player car uses 7 in races)."""
    m = p.memory
    tall = m[0xFF40] & 4
    vr = [vram(p, 0), vram(p, 1)]
    pals = obj_palettes(p)
    img = Image.new('RGB', (160, 144), MAGENTA)
    px = img.load()
    oam = [m[0xFE00 + i] for i in range(160)]
    for i in reversed(range(40)):  # lower index drawn last (on top)
        y, x, t, a = oam[i * 4:i * 4 + 4]
        if pal is not None and a & 7 != pal:
            continue
        y -= 16
        x -= 8
        h = 16 if tall else 8
        if tall:
            t &= 0xFE
        bank = (a >> 3) & 1
        for r in range(h):
            rr = h - 1 - r if a & 0x40 else r
            o = t * 16 + rr * 2
            lo, hi = vr[bank][o], vr[bank][o + 1]
            for c in range(8):
                cc = 7 - c if a & 0x20 else c
                v = ((lo >> (7 - cc)) & 1) | (((hi >> (7 - cc)) & 1) << 1)
                if v and 0 <= x + c < 160 and 0 <= y + r < 144:
                    px[x + c, y + r] = pals[a & 7][v]
    return img, oam


def main():
    st, n = sys.argv[1], int(sys.argv[2])
    keys = sys.argv[3:]
    p = gbrace.boot()
    with open(st, 'rb') as f:
        p.load_state(f)
    for k in keys:
        p.button_press(k)
    out = os.path.join(gbrace.BUILD, 'spr')
    os.makedirs(out, exist_ok=True)
    got = []

    def hook(ctx):  # end of the road routine 0:32AE: OAM = car set, its tiles still in VRAM
        if not got:
            got.append(render(p))
    for a in (0x35d8, 0x38db):
        p.hook_register(0, a, hook, None)
    for f in range(n):
        got.clear()
        p.tick(1, True)
        img, oam = got[0]
        img.resize((320, 288), 0).save(os.path.join(out, 'f%03d.png' % f))
        p.screen.image.convert('RGB').resize((320, 288), 0).save(os.path.join(out, 'g%03d.png' % f))
    p.stop(False)


if __name__ == '__main__':
    main()
