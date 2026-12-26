"""Run the GB game in PyBoy to the first race and save a state: gbrace.py [racer] [frames]
racer = number of Right presses on the racer select screen (0 = default racer).
-> build/gb_race[_N].state + build/gb_race[_N].png + build/gb_select_N.png"""
import hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROM = os.path.join(HERE, '..', '..', 'Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc')  # every tool and patch reads it here
ROM_SHA1 = 'dba18064c886cebe4c4be80f941622f377adab98'
if hashlib.sha1(open(ROM, 'rb').read()).hexdigest() != ROM_SHA1:
    sys.exit('%s is not Wacky Races (Europe) (En,Fr,De,Es,It,Nl) (SHA-1 %s expected)' % (ROM, ROM_SHA1))
BUILD = os.path.join(HERE, '..', 'build')
STEP = 80  # frames between two Right presses on the racer select screen


def boot():
    from pyboy import PyBoy  # here: the patches import this module for ROM only
    p = PyBoy(ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    return p


def state_path(racer):
    return os.path.join(BUILD, 'gb_race%s.state' % ('_%d' % racer if racer else ''))


def main():
    racer = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    shift = racer * STEP + (STEP if racer else 0)
    presses = [3730 + 220 * k + (shift if k >= 2 else 0) for k in range(8)]
    rights = [presses[1] + 220 + STEP * j for j in range(racer)]
    end = (int(sys.argv[2]) if len(sys.argv) > 2 else 5600) + shift
    p = boot()
    for n in range(1, end + 1):
        if n in presses or n in rights:
            p.button_press('a' if n in presses else 'right')
        elif n - 8 in presses or n - 8 in rights:
            p.button_release('a' if n - 8 in presses else 'right')
        if n == presses[-1] + 220:
            p.button_press('a')  # hold: accelerate
        if presses[0] <= n <= presses[2]:
            p.memory[0xCAD5] = 0xFF  # all racers unlocked (what the MUTTLEY cheat code sets)
        shot = n == end or n == presses[2] - 5
        p.tick(1, shot)
        if n == presses[2] - 5:
            p.screen.image.convert('RGB').save(os.path.join(BUILD, 'gb_select_%d.png' % racer))
    p.screen.image.convert('RGB').resize((320, 288), 0).save(state_path(racer)[:-6] + '.png')
    with open(state_path(racer), 'wb') as f:
        p.save_state(f)
    p.stop(False)


if __name__ == '__main__':
    main()
