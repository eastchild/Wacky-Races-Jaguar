"""GB ground bands (the grass beside the road) -> build/gbground/rampK.json: the colours over one period
of the band pattern (40 colours, one per GB step), for course K (0-8). On the GB each screen line shows a row of the pre-drawn road
whose palette (colour 0 = the ground) follows a pattern fixed in the world: the bands move with the
distance driven (they stop with the car). Measured: the ARCADE course at location K restarted
(scene 6 + 3j, tools/gbtracks.py ARCADE; the other modes' scenes leave on A), A pressed through the
card and the countdown then held (SKIP frames), car kept centred; per frame the fine position (step * 256 + C1D5) and the
colour of line LINE (the majority of the XS columns, both sides; skipped if the road centre has it).
The pattern repeats every PERIOD = 40 steps (measured: 10240 fine units on 7 courses): the ramp = the
majority colour per step % 40. patches/20_tracks.py stretches it over 1024 Burnout position units
(GPU: colour = ramp[(distance >> 2) & 255])."""
import io, json, os
from collections import Counter
from pyboy import PyBoy
import gbrace, gbtracks

OUT = os.path.join(gbrace.BUILD, 'gbground')
LINE, SKIP, FRAMES, PERIOD = 120, 1200, 1500, 40
XS = (1, 4, 7, 152, 155, 158)  # ground columns on both sides (a roadside object covers few of them)


def samples(k):
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb').read()))
    m = p.memory
    m[0xC1A0] = 6 + 3 * gbtracks.ARCADE.index(k)
    p.register_file.PC = 0x3DB8
    out = []
    for f in range(SKIP + FRAMES):
        if f < SKIP - 100 and f % 40 in (0, 8):  # A pressed anew through the card and the countdown
            (p.button_press if f % 40 == 0 else p.button_release)('a')
        elif f == SKIP - 100:
            p.button_press('a')
        for a in range(0xC1E2, 0xC1E7):
            m[a] = 0
        p.tick(1, f >= SKIP)
        if f >= SKIP and m[0xC1D3] | m[0xC1D4] << 8:
            im = p.screen.image.convert('RGB')
            cs = Counter(im.getpixel((x, LINE)) for x in XS).most_common(1)[0]
            road = {im.getpixel((x, LINE)) for x in (76, 80, 84)}
            if cs[1] >= 4 and cs[0] not in road:  # most columns agree (no object there), not the road's
                seg = ((m[0xC1D7] | m[0xC1D8] << 8) - 0xCC00) // 4
                out.append((seg * 120 + m[0xC1D6], cs[0]))
    p.stop(False)
    return out


def ramp(sm):
    """-> (purity, 40 colours: the majority per step % 40)."""
    bins = [Counter() for _ in range(PERIOD)]
    for step, c in sm:
        bins[step % PERIOD][c] += 1
    cols = [b.most_common(1)[0][0] if b else None for b in bins]
    for i in range(PERIOD):  # a step never sampled clean: the nearest one's colour
        if cols[i] is None:
            cols[i] = next(cols[(i + d) % PERIOD] for r in range(1, PERIOD) for d in (-r, r) if bins[(i + d) % PERIOD])
    return sum(b.most_common(1)[0][1] for b in bins if b) / len(sm), cols


def main():
    os.makedirs(OUT, exist_ok=True)
    for k in range(9):
        pur, cols = ramp(samples(k))
        json.dump({'period': PERIOD, 'ramp': cols}, open(os.path.join(OUT, 'ramp%d.json' % k), 'w'))
        print('gbground: course %d purity %.2f, %d colours' % (k, pur, len(set(cols))))


if __name__ == '__main__':
    main()
