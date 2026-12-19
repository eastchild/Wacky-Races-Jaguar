"""GB end-of-race podium -> build/gbpodium/: bg.png (podium, empty text box), char_I_P.png (GB racer
id I at place P, 32x64, opaque: the BG behind it included), font_C.png (8x8, chars $20-$7f).
From build/gb_prefinish.state (prefinish(): gbrace's ARCADE race just before the FINISH): the podium routine
02:756e puts the 3 racers' GB ids in CB00-CB02 (places 1-3), drawn as BG tiles 4x8 at map $9848 /
$9863 / $988d (= RECTS); the text box is map rows 15-17, columns 1-18, tile = char + $60. A hook
at 02:7590 (CB00-CB02 just built) sets the ids. Texts: read from the ROM by patches/30_menu.py."""
import os
from pyboy import PyBoy
import gbrace

OUT = os.path.join(gbrace.BUILD, 'gbpodium')
RECTS = [(64, 16), (24, 24), (104, 32)]  # places 1, 2, 3 (32 x 64 each)
BOX = (8, 120)  # text box: first character cell (18 x 3 cells of 8 x 8)


def prefinish():
    """build/gb_prefinish.state: gb_race.state's race (A held, car kept centred) 11150 frames on,
    just before its FINISH."""
    path = os.path.join(gbrace.BUILD, 'gb_prefinish.state')
    if os.path.exists(path):
        return
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb'))
    p.button_press('a')
    for _ in range(11150):
        for a in range(0xC1E2, 0xC1E7):
            p.memory[a] = 0
        p.tick(1, False)
    p.button_release('a')
    with open(path, 'wb') as f:
        p.save_state(f)
    p.stop(False)


def podium(ids):
    """-> PyBoy on the podium with racers ids (places 1-3), text box cleared."""
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(open(os.path.join(gbrace.BUILD, 'gb_prefinish.state'), 'rb'))

    def put(_):
        for i, v in enumerate(ids):
            p.memory[0xCB00 + i] = v
    p.hook_register(2, 0x7590, put, None)
    p.button_press('a')
    p.tick(470, False)
    p.button_release('a')
    p.tick(40, False)
    for r in range(15, 18):  # text box: spaces (the typing goes on: shots are taken right after)
        for c in range(1, 19):
            p.memory[0x9800 + 32 * r + c] = 0x80
    return p


def shot(p):
    p.tick(1, True)
    return p.screen.image.convert('RGB')


def empty():
    """char_8_2.png / char_8_3.png: places 2 and 3 empty (the TIME TRIAL podium shows the player
    alone; GB id 8 = nobody for gbmenu.s): a whole GB TIME TRIAL race on Arkansas (title Down x3,
    A pulsed every 200 frames from 4900), its podium (scene $41) at frame 19650."""
    p = gbrace.boot()
    ev = {3730: 'a', 3900: 'down', 3960: 'down', 4020: 'down', 4200: 'a', 4450: 'a', 4700: 'a'}
    for n in range(1, 19650):
        if n > 4900:
            if n % 200 == 8:
                p.button_release('a')
            elif n % 200 == 10 and n < 19200:
                p.button_press('a')
        elif n in ev:
            p.button_press(ev[n])
        if n <= 4900 and n - 8 in ev:
            p.button_release(ev[n - 8])
        if n >= 3730:
            p.memory[0xCAD5] = 0xFF
        p.tick(1, n > 19640)
    assert p.memory[0xC1A0] == 0x41, hex(p.memory[0xC1A0])
    im = p.screen.image.convert('RGB')
    for k, (x, y) in enumerate(RECTS[1:], 2):
        im.crop((x, y, x + 32, y + 64)).save(os.path.join(OUT, 'char_8_%d.png' % k))
    p.stop(False)


def main():
    os.makedirs(OUT, exist_ok=True)
    empty()
    prefinish()
    for i in range(8):  # ids (i, i+1, i+2): every id at every place
        ids = [(i + k) % 8 for k in range(3)]
        p = podium(ids)
        im = shot(p)
        if i == 0:
            im.save(os.path.join(OUT, 'bg.png'))
        for k, (x, y) in enumerate(RECTS):
            im.crop((x, y, x + 32, y + 64)).save(os.path.join(OUT, 'char_%d_%d.png' % (ids[k], k + 1)))
        if i == 0:  # the font: chars $20-$7f written into the box, 54 per screen
            for start in range(0x20, 0x80, 54):
                cs = list(range(start, min(start + 54, 0x80)))
                for n in range(54):
                    p.memory[0x9800 + 32 * (15 + n // 18) + 1 + n % 18] = (cs[n] if n < len(cs) else 0x20) + 0x60
                im = shot(p)
                for n, c in enumerate(cs):
                    x, y = BOX[0] + 8 * (n % 18), BOX[1] + 8 * (n // 18)
                    im.crop((x, y, x + 8, y + 8)).save(os.path.join(OUT, 'font_%02x.png' % c))
        p.stop(False)


if __name__ == '__main__':
    main()
