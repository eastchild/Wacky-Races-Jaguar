"""GB bridges (segment byte 3 = surface per third of a segment, table 01:641c; type 2 = a bridge:
logs over water on Arkansas / Oregon, grey planks over a dark chasm on Missouri, over a grey gap on
Michigan) -> build/gbsurface/waterK.json (ramp: the ground's 40 band colours under the bridge, as
tools/gbground.py's; depth: GB steps ahead of the car shown on the bridge in the screen) and
waterK.png (a race screen without sprites, the car at a bridge's start: patches/20_tracks.py
unprojects the planks from its lines up to depth). Course K = location K (0-8) driven in ARCADE, A
held, car centred. A data step q shows at the car when the car is at q + 120 (as the objects:
measured on Arkansas, the water reaches line 125 at q + ~106, line 125 being ~14 steps ahead)."""
import io, json, os, sys
from collections import Counter
from pyboy import PyBoy
import gbrace, gbtracks
from gbground import ramp, LINE, XS, SKIP

OUT = os.path.join(gbrace.BUILD, 'gbsurface')
DELAY, FRAMES = 120, 9000  # each location has one special surface type (1-4): any non-zero
# shot at this bridge (data step of its start) instead of the longest one: Oregon's longest (step 4200)
# sits on a hill, where it looks narrower than the flat road (the planks were stretched to 62% of the
# road); on the flat an Oregon bridge is the road's full width (PyBoy, every line of its first bridge)
SHOT = {6: 640}


def surface(rom, k):
    """Location k's ARCADE course -> surface type per GB step."""
    d = open(os.path.join(gbrace.BUILD, 'gbtrack', 'arcade%d.bin' % k), 'rb').read()
    return [rom[0x641c + 3 * d[4 * s + 3] + 2 - t] for s in range(len(d) // 4) for t in range(3) for _ in range(40)]  # thirds last first


def longest(typ):
    """Longest bridge (GB steps), at most 100."""
    n = best = 0
    for t in typ:
        n = n + 1 if t else 0
        best = max(best, n)
    return min(best, 100)


def depth(k, typ):
    """GB steps of the shot's bridge shown from the car (SHOT's, else the longest's)."""
    if k in SHOT:
        return min(next(i for i in range(SHOT[k], len(typ)) if not typ[i]) - SHOT[k], 100) - 3
    return longest(typ) - 3


def run(k, typ):
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb').read()))
    m = p.memory
    m[0xC1A0] = 6 + 3 * gbtracks.ARCADE.index(k)
    p.register_file.PC = 0x3DB8
    on = lambda a, b: all(typ[q] for q in range(max(a, 0), b))
    out, shot, last = [], None, max(i for i, t in enumerate(typ) if t) + DELAY + 40
    dp = depth(k, typ)
    for f in range(SKIP + FRAMES):
        if f < SKIP - 100 and f % 40 in (0, 8):
            (p.button_press if f % 40 == 0 else p.button_release)('a')
        elif f == SKIP - 100:
            p.button_press('a')
        for a in range(0xC1E2, 0xC1E7):
            m[a] = 0
        m[0xFF40] &= ~0x22  # sprites and window off (rendering only)
        p.tick(1, f >= SKIP)
        if f < SKIP:
            continue
        pos = ((m[0xC1D7] | m[0xC1D8] << 8) - 0xCC00) // 4 * 120 + m[0xC1D6]
        q = pos - DELAY
        if pos > last:
            break
        im = p.screen.image.convert('RGB')
        if on(q + 12, q + 24):  # line LINE (~18 steps ahead) over the bridge: its band colour
            out.append((pos, Counter(im.getpixel((x, LINE)) for x in XS).most_common(1)[0][0]))
        if shot is None and q >= SHOT.get(k, 0) and on(q, q + dp):  # the bridge from the car to dp steps ahead
            shot = im
    p.stop(False)
    return out, shot


def main():
    os.makedirs(OUT, exist_ok=True)
    rom = open(gbrace.ROM, 'rb').read()
    for k in range(9):
        typ = surface(rom, k)
        if not any(typ) or (len(sys.argv) > 1 and str(k) not in sys.argv[1:]):
            continue
        sm, shot = run(k, typ)
        assert sm and shot, 'course %d: no water sample / screen' % k
        pur, cols = ramp(sm)
        json.dump({'ramp': cols, 'depth': depth(k, typ)}, open(os.path.join(OUT, 'water%d.json' % k), 'w'))
        shot.save(os.path.join(OUT, 'water%d.png' % k))
        print('gbsurface: course %d water purity %.2f, %d colours, %d samples' % (k, pur, len(set(cols)), len(sm)))


if __name__ == '__main__':
    main()
