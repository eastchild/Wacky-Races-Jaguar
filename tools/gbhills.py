"""GB hills -> build/gbhills.json: the race screen's vertical offset (SCY FF42 - $2a, GB lines; $2a
on flat road) by segment byte 1 (hill phase: 1-4 + $82 up, 5-8 + $86 down, 10-15 both, $88 flat)
and step in the segment, measured over the 9 ARCADE courses (raced from build/gb_race.state as
tools/gbground.py, A held, car centred). The GB has no 3D hills: it scrolls the road region (the
horizon goes up by the offset). patches/20_tracks.py hills() turns it into Burnout slopes.
-> {"byte1": [offset at step 0..119]} (averaged; steps never seen are interpolated)."""
import io, json, os
from collections import defaultdict
from pyboy import PyBoy
import gbrace, gbtracks
from gbground import SKIP

FLAT, FRAMES = 0x2a, 6000


def run(k, acc):
    d = open(os.path.join(gbrace.BUILD, 'gbtrack', 'arcade%d.bin' % k), 'rb').read()
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb').read()))
    m = p.memory
    m[0xC1A0] = 6 + 3 * gbtracks.ARCADE.index(k)
    p.register_file.PC = 0x3DB8
    for f in range(SKIP + FRAMES):
        if f < SKIP - 100 and f % 40 in (0, 8):
            (p.button_press if f % 40 == 0 else p.button_release)('a')
        elif f == SKIP - 100:
            p.button_press('a')
        for a in range(0xC1E2, 0xC1E7):
            m[a] = 0
        m[0xC52A] = 0x99
        p.tick(1, False)
        if f > SKIP:
            seg = ((m[0xC1D7] | m[0xC1D8] << 8) - 0xCC00) // 4
            acc[d[4 * seg + 1]][m[0xC1D6]].append(m[0xFF42] - FLAT)
    p.stop(False)


def main():
    acc = defaultdict(lambda: defaultdict(list))
    for k in range(9):
        run(k, acc)
    out = {}
    for b1, steps in acc.items():
        pts = sorted((s, sum(v) / len(v)) for s, v in steps.items() if 0 <= s < 120)
        prof = []
        for s in range(120):  # linear interpolation between measured steps
            lo = max((p for p in pts if p[0] <= s), default=pts[0])
            hi = min((p for p in pts if p[0] >= s), default=pts[-1])
            prof.append(lo[1] if hi[0] == lo[0] else lo[1] + (hi[1] - lo[1]) * (s - lo[0]) / (hi[0] - lo[0]))
        out[str(b1)] = [round(v, 2) for v in prof]
    json.dump(out, open(os.path.join(gbrace.BUILD, 'gbhills.json'), 'w'))
    print('gbhills: byte 1 values', sorted(int(b) for b in out))


if __name__ == '__main__':
    main()
