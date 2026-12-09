"""GB opponents (the convoy, 01:58e1 / 01:59ec) per course -> build/gbpack.json for 50_road.py / road.s.
The GB drives no opponent: 7 cars in a column C500 GB steps apart, the rearmost at C50C-C50E (steps
<< 8), moved by the speed C50A (1/256 step per frame), which goes +-3 per frame towards the pacing
list's speed (C506: entries (frames, speed); $ff = two entries, the first if the player is 1st or
2nd and not past segment CB54 / 4, else the second; frames 0 = jump to the word after), -$40 BABY
/ +$10 KAMIKAZE; more than C502 steps ahead of the player: speed $80; more than C504 behind: put
back there. Order: C50F (front first) = an 8-id list without the player's id (ARCADE / ENDURANCE:
FF91, from the course; CHAMPIONSHIP: one of the 8 lists at 1:60d6, FFD3 & 7 at random).
Read at the countdown (C1F0 set: nothing moves yet) of each set's courses (gbtracks.py's scenes)."""
import io, json, os
from pyboy import PyBoy
import gbtracks

OUT = os.path.join(gbtracks.BUILD, 'gbpack.json')


def countdown(scene, mode):
    p = PyBoy(gbtracks.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbtracks.BUILD, 'gb_race.state'), 'rb').read()))
    m = p.memory
    m[0xC1A0] = scene
    if mode is not None:
        m[0xC1C4] = mode
    p.register_file.PC = 0x3DB8
    for _ in range(900):
        p.tick(1, False)
        if m[0xC1F0] and m[0xC507] >= 0x40 and m[0xC50C] << 8 | m[0xC50D] == 0x20:
            return p
    raise AssertionError('scene %x: no countdown' % scene)


def pacing(m, a0):
    """The list from a0 (bank 1) -> words: (frames, speed), ($ffff, frames, speed, frames, speed),
    (0, the target's byte offset); entries in address order (the jumps go back before a0)."""
    b = lambda a: m[1, a] if a >= 0x4000 else m[a]
    w = lambda a: b(a) | b(a + 1) << 8
    ents, todo = {}, [a0]
    while todo:
        a = todo.pop()
        while a not in ents:
            if b(a) == 0xff:
                ents[a] = (9, [0xffff, w(a + 1), w(a + 3), w(a + 5), w(a + 7)])
            elif w(a) == 0:
                ents[a] = (4, [0, w(a + 2)])
                todo.append(w(a + 2))
                break
            else:
                ents[a] = (4, [w(a), w(a + 2)])
            a += ents[a][0]
    addrs = sorted(ents)
    assert all(a + ents[a][0] == n for a, n in zip(addrs, addrs[1:])), 'list %x: not one block' % a0
    off, o = {}, 0
    for a in addrs:
        off[a] = o
        o += 2 * len(ents[a][1])
    words = []
    for a in addrs:
        v = ents[a][1]
        words += [0, off[v[1]]] if v[0] == 0 else v
    return words, off[a0]


def course(scene, mode, champ):
    p = countdown(scene, mode)
    m = p.memory
    w = lambda a: m[a] | m[a + 1] << 8
    words, start = pacing(m, w(0xC506))
    order = [m[1, 0x60d6 + i] for i in range(64)] if champ else [m[1, w(0xFF91) + i] for i in range(8)]
    assert sorted(order[:8]) == list(range(8)), order
    d = dict(gap=w(0xC500), ahead=w(0xC502), behind=w(0xC504), cb54=w(0xCB54), start=start, list=words, order=order)
    p.stop(False)
    return d


def main():
    out = {'arcade': [None] * 9, 'endurance': [None] * 9, 'championship': [None] * 9}
    for j, k in enumerate(gbtracks.ARCADE):
        out['arcade'][k] = course(6 + 3 * j, None, False)
    for j, k in enumerate(gbtracks.ENDURE):
        out['endurance'][k] = course(0x60 + 2 * j, 3, False)
    for j, k in enumerate(gbtracks.CHAMP):
        out['championship'][k] = course(0x24 + 3 * j, 1, True)
    json.dump(out, open(OUT, 'w'))
    print('gbpack: convoy data of %d courses' % sum(len(v) for v in out.values()))


if __name__ == '__main__':
    main()
