"""GB item effects (PyBoy) for 10_cars.py / road.s / hud.s: gbitems.py -> build/gbitems/
w.json: item 11 (W, GB 01:5506): per GB car, OBJ palette 7 (the car) colours 1-3 for each value of
  C1F4 & 15 (16 palettes: the car turns blue and back), and its own colours 1-3 before.
bolt-1.png / bolt1.png: item 13 (lightning, 01:4555): the small / big bolt (drawn at the centre
  place: GB C1FB 116 / 84), RGBA, from its left edge and top to the screen's bottom; bolts.json:
  their GB screen x, y there (the other places: + the place table 01:4693's x offsets).
cloud.png: an opponent hit (C518 3..$17, projectile or lightning): the dust cloud at its largest, RGBA."""
import json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbrace, gbsprites

OUT = os.path.join(gbrace.BUILD, 'gbitems')
USE = 1100  # frame the item is given (C529, roulette ready) then fired (B, 1102-1106)


def race(racer, item):
    p = gbrace.boot()
    with open(gbrace.state_path(racer), 'rb') as f:
        p.load_state(f)
    p.button_press('a')
    for f in range(1, USE + 7):
        if f == USE:
            p.memory[0xC529], p.memory[0xC1F1] = item, 0x80
        if f == USE + 2:
            p.button_press('b')
        if f == USE + 6:
            p.button_release('b')
        p.tick(1, False)
    return p


def wpal(racer):
    p = race(racer, 0)
    own = gbsprites.obj_palettes(p)[7][1:]
    p.stop(False)
    p = race(racer, 11)
    got = {}
    for _ in range(200):
        p.tick(1, False)
        t = p.memory[0xC1F4]
        assert t, 'W over'
        # C1F5: its colours 1-3, put in OBJ palette 7 by the car line's raster (00:2255; the
        # frame's end has other colours there: the black outline turns blue only here)
        v = [p.memory[0xC1F5 + 2 * j] | p.memory[0xC1F6 + 2 * j] << 8 for j in range(3)]
        pal = [[(c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31] for c in v]
        # (the palette is written for the next frame: keep a C1F4 step's last frame)
        got[t & 15] = pal
    p.stop(False)
    assert len(got) == 16, sorted(got)
    return own, [got[x] for x in range(16)]


def sprite(img):
    im = img.convert('RGBA')
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            if px[x, y][:3] == gbsprites.MAGENTA:
                px[x, y] = (0, 0, 0, 0)
    return im


AREA = (50, 44, 110, 144)  # (the big bolt's top: GB y 49)
BOLT = ((248, 248, 248), (200, 208, 248), (152, 160, 248))  # its 3 colours on the PyBoy screen


def bolts():
    """The bolt: its colours in the centre place's area (below the mountains' snow; sprites are
    multiplexed: OAM at the frame's end does not hold it)."""
    p = race(0, 13)
    out = {}
    for _ in range(120):
        p.tick(1, True)
        e = p.memory[0xC1FB]
        if e in (116, 84):
            im = p.screen.image.convert('RGB').crop(AREA)
            im.putdata([c if c in BOLT else gbsprites.MAGENTA for c in im.getdata()])
            im = sprite(im)
            bb = im.getbbox()
            assert bb[3] == AREA[3] - AREA[1], bb  # down to the screen's bottom
            out[-1 if e == 116 else 1] = im.crop(bb), AREA[0] + bb[0], AREA[1] + bb[1]
    p.stop(False)
    return out


CLOUD = ((160, 128, 72), (248, 200, 112))  # its own 2 colours on the PyBoy screen (+ black)
HIT = 1150  # an opponent hit forced (C518 = 1) as the rival comes near, right of the road


def cloud():
    """The cloud's 2 colours are those of no other sprite or tile: its box on the screen (+ 1 px of black
    outline); one design, scaled by distance: kept at its largest, uncut by the screen's edges."""
    p = gbrace.boot()
    with open(gbrace.state_path(0), 'rb') as f:
        p.load_state(f)
    p.button_press('a')
    best = None
    for f in range(1, HIT + 30):
        if f == HIT:
            p.memory[0xC518] = 1
        p.tick(1, f >= HIT)
        if f < HIT or not 3 <= p.memory[0xC518] <= 0x17:
            continue
        im = p.screen.image.convert('RGB')
        bb = Image.frombytes('L', im.size, bytes(255 if c in CLOUD else 0 for c in im.getdata())).getbbox()
        if bb and bb[0] > 1 and bb[2] < 159 and (best is None or bb[2] - bb[0] > best.size[0]):
            best = im.crop((bb[0] - 1, bb[1] - 1, bb[2] + 1, bb[3] + 1))
    p.stop(False)
    assert best and best.size[0] >= 30, best and best.size
    out = best.convert('RGBA')
    out.putdata([c if c[:3] in CLOUD + ((0, 0, 0),) else (0, 0, 0, 0) for c in out.getdata()])
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    b = bolts()
    for v, (im, x, y) in b.items():
        im.save(os.path.join(OUT, 'bolt%d.png' % v))
    json.dump({v: [x, y] for v, (im, x, y) in b.items()}, open(os.path.join(OUT, 'bolts.json'), 'w'))
    cloud().save(os.path.join(OUT, 'cloud.png'))
    w = [wpal(r) for r in range(8)]
    json.dump([{'own': own, 'w': pals} for own, pals in w], open(os.path.join(OUT, 'w.json'), 'w'))
    print('gbitems: bolts, cloud, W palettes of 8 cars')


if __name__ == '__main__':
    main()
