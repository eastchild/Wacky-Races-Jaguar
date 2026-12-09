"""GB course scenery -> build/gbscene/panK.png (K = course 0-8): the upper region of the race
screen down to the road (lines 0-93: sky gradient, clouds, mountains, New York's lit city) over
the whole panorama width, without the HUD sprites, and screenK.png (a whole race screen without
sprites, for the road texture and ground colours).
screenK: the course started as in tools/gbtracks.py (scene $42 + 3k), the panorama scroll of the
upper region (C779, written to SCX at line 0) forced to 0.
panK: the location's ARCADE course raced from build/gb_race.state (as tools/gbground.py), on a flat
stretch (SCY FF42 = $2a, its value on flat road on every course; hills move it), C779 forced to 0
then 96. Width 236 px (map columns 236-255 hold other tiles: the game never scrolls there), New
York 256 (its panorama wraps). Lines 0-93: the GB ground starts at line 94 (20_tracks.py GB_G0); the
first version kept lines 0-72 and lost the panorama's bottom band (New York's lit buildings and
trees, the hills and grass of the others)."""
import io, os
from pyboy import PyBoy
from PIL import Image
import gbtracks
from gbground import SKIP

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, '..', '..', 'Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc')
BUILD = os.path.join(HERE, '..', 'build')
WIDTH, LINES = 236, 94
NEWYORK = 4
FLAT = 0x2a


def screen(k, state):
    p = PyBoy(ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(state))
    p.memory[0xC1A0] = 0x42 + 3 * k
    p.register_file.PC = 0x3DB8
    p.button_press("a")  # accelerate (else TIME OVER ends the race)
    p.tick(1000 if k == NEWYORK else 700, False)  # New York: intro card and a wipe until ~850
    for _ in range(3):  # the value goes through the game's frame
        p.memory[0xC779] = 0
        p.memory[0xFF40] &= ~0x22  # sprites and window off
        p.tick(1, True)
    p.screen.image.convert('RGB').save(os.path.join(BUILD, 'gbscene', 'screen%d.png' % k))
    p.stop(False)


def panorama(k, state):
    p = PyBoy(ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(state))
    m = p.memory
    m[0xC1A0] = 6 + 3 * gbtracks.ARCADE.index(k)
    p.register_file.PC = 0x3DB8
    flat = 0
    for f in range(SKIP + 6000):
        if f < SKIP - 100 and f % 40 in (0, 8):
            (p.button_press if f % 40 == 0 else p.button_release)('a')
        elif f == SKIP - 100:
            p.button_press('a')
        for a in range(0xC1E2, 0xC1E7):
            m[a] = 0
        m[0xC52A] = 0x99  # TIME
        p.tick(1, False)
        flat = flat + 1 if f > SKIP + 100 and m[0xFF42] == FLAT and m[0xC770] == 0 else 0
        if flat == 40:
            break
    assert flat == 40, 'course %d: no flat stretch' % k
    p.button_release('a')
    width = 256 if k == NEWYORK else WIDTH
    pan = Image.new('RGB', (256, LINES))
    for scx in (0, 96):
        for _ in range(3):
            m[0xC779] = scx
            m[0xFF40] &= ~0x22
            p.tick(1, True)
        pan.paste(p.screen.image.convert('RGB').crop((0, 0, 160, LINES)), (scx, 0))
    pan.crop((0, 0, width, LINES)).save(os.path.join(BUILD, 'gbscene', 'pan%d.png' % k))
    p.stop(False)


def main():
    state = open(os.path.join(BUILD, 'gb_race.state'), 'rb').read()
    os.makedirs(os.path.join(BUILD, 'gbscene'), exist_ok=True)
    for k in range(9):
        screen(k, state)
        panorama(k, state)


if __name__ == '__main__':
    main()
