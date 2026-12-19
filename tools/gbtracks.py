"""Segment lists of the 9 GB courses -> build/gbtrack/courseK.bin (K = course 0-8), their ARCADE
versions -> build/gbtrack/arcadeK.bin, their ENDURANCE versions -> build/gbtrack/enduranceK.bin and
their CHAMPIONSHIP versions -> build/gbtrack/championshipK.bin (same location K).
From the race state of gbrace.py, the scene loop (0:3DB8) is restarted on the course's first
scene (0x42 + 3K, as the course jump table 06:4893 does); the course loads its segment list
at C000+0C00 (4 bytes per segment: curve descriptor (bit 7 = other side), ?, ?, ?)."""
import io, os
from pyboy import PyBoy

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, '..', '..', 'Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc')
BUILD = os.path.join(HERE, '..', 'build')
NAMES = ['Arkansas', 'Hawaii', 'Alaska', 'Missouri', 'New York', 'Michigan', 'Oregon', 'Nevada', 'Mississippi']


# ARCADE has its own 9 courses (scenes 6 + 3j, j = order of the challenges FUN / SUPER / CRAZY),
# with 2 CHECK POINTs (patterns $6c / $71 / $73 = kind 5, at 1/3 and 2/3); the scenes $42 + 3k above (no CHECK POINT)
# are the other modes'. Arcade course j is at location ARCADE[j] (checked on the panoramas).
ARCADE = [0, 3, 8, 7, 2, 4, 6, 5, 1]
# ENDURANCE has its own 9 too (raced in a row: card scene $60 + 2j, race $61 + 2j; C1C4 = 3), with 6
# CHECK POINTs (one every ~1/7: each and the FINISH eliminate the last). Course j is at location
# ENDURE[j] (the scenes' graphics loads = the course scenes' $42 + 3k + 1).
ENDURE = [8, 0, 6, 3, 7, 5, 2, 4, 1]
# CHAMPIONSHIP: 9 courses in a row (card scene $24 + 3j, race $25 + 3j, points $26 + 3j; C1C4 = 1) at
# locations CHAMP[j]: the same roads as the course scenes ($42 + 3k), other bonus objects (more W).
CHAMP = [6, 1, 2, 3, 4, 5, 0, 7, 8]


def capture(state, scene, mode=None):
    p = PyBoy(ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(state))
    p.memory[0xC1A0] = scene
    if mode is not None:
        p.memory[0xC1C4] = mode
    p.register_file.PC = 0x3DB8
    p.tick(700, False)
    d = bytes(p.memory[0xCC00:0xD000])
    p.stop(False)
    assert sum(1 for i in range(0, len(d), 4) if d[i + 2]) > 100, 'scene %x: no segment list' % scene
    return d


def main():
    state = open(os.path.join(BUILD, 'gb_race.state'), 'rb').read()
    os.makedirs(os.path.join(BUILD, 'gbtrack'), exist_ok=True)
    for k in range(len(NAMES)):
        open(os.path.join(BUILD, 'gbtrack', 'course%d.bin' % k), 'wb').write(capture(state, 0x42 + 3 * k))
    for j, k in enumerate(ARCADE):
        d = capture(state, 6 + 3 * j)
        assert sum(1 for i in range(0, len(d), 4) if d[i + 2] in (0x6c, 0x71, 0x73)) == 2, 'arcade %d: CHECK POINTs' % j
        open(os.path.join(BUILD, 'gbtrack', 'arcade%d.bin' % k), 'wb').write(d)
    for j, k in enumerate(ENDURE):
        d = capture(state, 0x60 + 2 * j, 3)
        assert sum(1 for i in range(0, len(d), 4) if d[i + 2] in (0x6c, 0x71, 0x73)) == 6, 'endurance %d: CHECK POINTs' % j
        open(os.path.join(BUILD, 'gbtrack', 'endurance%d.bin' % k), 'wb').write(d)
    for j, k in enumerate(CHAMP):
        d = capture(state, 0x24 + 3 * j, 1)
        c = open(os.path.join(BUILD, 'gbtrack', 'course%d.bin' % k), 'rb').read()
        assert all(d[i] == c[i] for i in range(len(d)) if i % 4 != 2), 'championship %d: not the course road' % j
        open(os.path.join(BUILD, 'gbtrack', 'championship%d.bin' % k), 'wb').write(d)


if __name__ == '__main__':
    main()
