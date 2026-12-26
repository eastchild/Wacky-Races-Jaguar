"""Extract a racer's car poses from the GB race (PyBoy).
gbcar.py [racer] -> build/car[N]/{c0a,c0b,l1..l4,r1..r4,x01..x21,b1,b2}.png (RGBA, GB pixels, transparent background)
c0a/c0b = straight (the two wheel frames), l/r 1-4 = the 4 steering levels of each side (the GB
alternates two bounce frames per level; one is kept per level)."""
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbrace, gbsprites

BOX = (40, 90, 120, 144)  # player car area on the GB screen (its sprites use OBJ palette 7)


def car_image(img):
    im = img.crop(BOX).convert('RGBA')
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            if px[x, y][:3] == gbsprites.MAGENTA:
                px[x, y] = (0, 0, 0, 0)
    return im.crop(im.getbbox())


def run(racer, key, n=40):
    """Distinct car images in order of appearance and the per-frame sequence of their indexes."""
    p = gbrace.boot()
    with open(gbrace.state_path(racer), 'rb') as f:
        p.load_state(f)
    got = []

    def hook(ctx):  # end of the road routine 0:32AE: OAM = car set, its tiles still in VRAM
        if not got:
            got.append(gbsprites.render(p, 7)[0])
    for a in (0x35d8, 0x38db):
        p.hook_register(0, a, hook, None)
    if key:
        p.button_press(key)
    ims, keys, seq = [], [], []
    for _ in range(n):
        got.clear()
        p.tick(1, False)
        im = car_image(got[0])
        b = im.tobytes() + bytes(im.size)
        if b not in keys:
            keys.append(b)
            ims.append(im)
        seq.append(keys.index(b))
    p.stop(False)
    return ims, seq


HIT = 1200  # frame of the forced bomb hit (the race runs from the state + A)


def boom(racer):
    """The explosion (GB 0:0e75, animation 01:562f): a bomb forced at HIT (C522 = 1 = explosion, on
    the car: C523 / C524 as 0:0e20 tests). C1FF = step 1..21, + 1 every 8 frames, then $80 (the car
    hidden while it is put back mid-road). -> the image of each step (its 4th frame), cropped
    48 x (up to the car's bottom) around the car's centre (the frames' anchor: x2 = the 96 px of
    10_cars' frames, bottom = the car's)."""
    p = gbrace.boot()
    with open(gbrace.state_path(racer), 'rb') as f:
        p.load_state(f)
    got = []

    def hook(ctx):
        if not got:
            got.append(gbsprites.render(p, 7)[0])
    for a in (0x35d8, 0x38db):
        p.hook_register(0, a, hook, None)
    p.button_press('a')
    car, steps, last, run = None, [], 0, 0
    for f in range(1, HIT + 400):
        if f == HIT:
            p.memory[0xC522], p.memory[0xC523], p.memory[0xC524] = 1, 0x75, -p.memory[0xC1E6] & 255
        got.clear()
        p.tick(1, False)
        s = p.memory[0xC1FF]
        if f == HIT - 1:
            car = got[0]
        if s != last:
            last, run = s, 0
        run += 1
        if s == 0x80:
            break
        if run == 4 and s == len(steps) + 1:
            steps.append(got[0])
    p.stop(False)
    assert s == 0x80 and len(steps) >= 9, (racer, s, len(steps))  # 21, 9 for GB racer id 7 (01:562f)
    bb = opaque(car.crop(BOX)).getbbox()
    cx, bot = BOX[0] + (bb[0] + bb[2]) // 2, BOX[1] + bb[3]
    out = []
    for img in steps:
        im = opaque(img.crop((cx - 24, 40, cx + 24, 144)))
        top, low = im.getbbox()[1::2]  # shortcut: a wreck lower than the car (GB car 5: 3 px) is drawn on its line
        out.append(img.crop((cx - 24, 40 + top, cx + 24, max(bot, 40 + low))))
    for i, im in enumerate(out):
        im = im.convert('RGBA')
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                if px[x, y][:3] == gbsprites.MAGENTA:
                    px[x, y] = (0, 0, 0, 0)
        out[i] = im
    return out


def bounce(racer):
    """The car tilted while it bounces off a rival (GB 01:6299, steps 1-6 of 01:62f6: sprite entry
    byte 0 for C526 = $01, byte 1 for $81): a bounce forced at HIT -> [image for $01, image for $81]."""
    out = []
    for side in (0x01, 0x81):
        p = gbrace.boot()
        with open(gbrace.state_path(racer), 'rb') as f:
            p.load_state(f)
        got = []

        def hook(ctx):
            if not got:
                got.append(gbsprites.render(p, 7)[0])
        for a in (0x35d8, 0x38db):
            p.hook_register(0, a, hook, None)
        p.button_press('a')
        seen = set()
        for f in range(1, HIT + 24):
            if f == HIT:
                p.memory[0xC526], p.memory[0xC527], p.memory[0xC528], p.memory[0xC525] = side, 0xf6, 0x62, 0
            got.clear()
            p.tick(1, False)
            if f >= HIT + 8:  # step 2 on (the OAM shows the previous frame's)
                im = car_image(got[0])
                seen.add(im.tobytes() + bytes(im.size))
        p.stop(False)
        assert len(seen) == 1, (racer, side, len(seen))  # one image per side
        out.append(im)
    return out


def opaque(im):
    """Mask (255 = a sprite pixel) of a sprite layer image."""
    return Image.frombytes('L', im.size, bytes(0 if c == gbsprites.MAGENTA else 255 for c in im.convert('RGB').getdata()))


def main():
    racer = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    out = os.path.join(gbrace.BUILD, 'car%s' % (racer or ''))
    os.makedirs(out, exist_ok=True)
    still, _ = run(racer, None)
    still[0].save(os.path.join(out, 'c0a.png'))
    still[-1].save(os.path.join(out, 'c0b.png'))
    sk = [i.tobytes() for i in still]
    for key, tag in (('left', 'l'), ('right', 'r')):
        ims, seq = run(racer, key, 60)
        ramp = [i for i in ims if i.tobytes() not in sk]
        last = seq[-1]  # the full lock alternates two frames: keep the one shown at the end
        top = ims[last]
        ramp = [i for i in ramp if i is not top]
        n = len(ramp)
        lv = [ramp[0], ramp[n // 3], ramp[(2 * n) // 3], top]
        for k, im in enumerate(lv):
            im.save(os.path.join(out, '%s%d.png' % (tag, k + 1)))
        # the other frame of the full lock's alternation (wheels turning; 4-5 frames each)
        other = next(i for i in reversed(seq) if i != last)
        ims[other].save(os.path.join(out, '%s4b.png' % tag))
        print(racer, key, len(ims), [i.size for i in lv])
    for k, im in enumerate(boom(racer)):  # x01..x21: the explosion steps (10_cars' crash sequence)
        im.save(os.path.join(out, 'x%02d.png' % (k + 1)))
    for k, im in enumerate(bounce(racer)):  # b1 / b2: tilted (bounce off a rival, C526 $01 / $81)
        im.save(os.path.join(out, 'b%d.png' % (k + 1)))


if __name__ == '__main__':
    main()
