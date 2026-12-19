"""GB object graphics read from the ROM (patches/20_tracks.py: the roadside and on-road objects).
Frames: frame pointer p (bank b): rom[p-1] = n sprites (8x16), word at p = tile data (same bank, 32
bytes per sprite), then n (dy, dx) signed bytes. Colours: the game sets OBJ palettes 0-4 every frame
from palette numbers taken in the table 2E:71E1 (6 bytes: colours 1-3). (Its PyBoy measurement of
the roadside patterns, build/gbobj, was replaced by 20_tracks.py roadside(), decoded from the ROM.)"""
from PIL import Image
from gbrace import ROM

rom = open(ROM, 'rb').read()


def rd(b, a):
    return rom[b * 0x4000 + a - 0x4000]


def frame(b, p):
    """-> (n, tiles, [(dy, dx)])"""
    n = rd(b, p - 1)
    t = rd(b, p) | rd(b, p + 1) << 8
    s = lambda v: v - 256 if v > 127 else v
    return n, t, [(s(rd(b, p + 2 + 2 * i)), s(rd(b, p + 3 + 2 * i))) for i in range(n)]


def palette(n, table=0x71e1):
    """Object palette n (ROM 2E:71E1, 6 bytes = colours 1-3; 2E:7337 on the courses with FF97 set,
    New York / Michigan) -> 4 RGB (colour 0 transparent)."""
    a = 0x2e * 0x4000 + table - 0x4000 + 6 * n
    cols = [(0, 0, 0)]
    for c in range(3):
        w = rom[a + 2 * c] | rom[a + 2 * c + 1] << 8
        cols.append(tuple((w >> s & 31) * 255 // 31 for s in (0, 5, 10)))
    return cols


def image(b, p, pal):
    """Frame (b, p) with a 4-colour palette (colour 0 transparent) -> RGBA image."""
    n, t, offs = frame(b, p)
    x0, y0 = min(d[1] for d in offs), min(d[0] for d in offs)
    w, h = max(d[1] for d in offs) - x0 + 8, max(d[0] for d in offs) - y0 + 16
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for i, (dy, dx) in enumerate(offs):
        for row in range(16):
            lo, hi = rd(b, t + 32 * i + 2 * row), rd(b, t + 32 * i + 2 * row + 1)
            for col in range(8):
                c = (lo >> (7 - col) & 1) | (hi >> (7 - col) & 1) << 1
                if c:
                    im.putpixel((dx - x0 + col, dy - y0 + row), pal[c] + (255,))
    return im
