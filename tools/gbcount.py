"""GB race start countdown ("3", "2", "1" growing, then the flag) -> build/gbcount/: fN.png (RGBA,
cropped to its pixels) and count.json {frames: [[x, y] per unique image], seq: [image or -1 per GB
frame from the first digit], go: frame of the start}. From gb_race.state, the ARCADE course 1 is
restarted (scene 6, as tools/gbtracks.py), no button held: the scene stays still, so the countdown
= the pixels that differ in BOX from the frame REF (before the "3"). Measured: "3" frames 747-808
(grows for 30 frames), "2" 809-870, "1" 871-932, start 933, the flag sweeps 949-960.
Also placeK.png (K = 1-3) + places.json [[x, y] per place]: the big "1ST" / "2ND" / "3RD" shown from
the line until the wipe (same in every language): gbpodium's prefinish state, the place C52B forced,
the pixels differing from place 5's frame (nothing shown) in PBOX; the GB composes it into the
panorama's tiles, only its black and orange are kept (the panorama's colour 0 around it dropped)."""
import io, json, os
from PIL import Image, ImageChops
from pyboy import PyBoy
import gbrace
import gbpodium

OUT = os.path.join(gbrace.BUILD, 'gbcount')
REF, FIRST, GO, LAST = 730, 747, 933, 961
BOX = (56, 32, 160, 100)
PBOX, PFRAME = (24, 47, 160, 100), 150  # below the HUD's POS; 35 frames after the line (prefinish + 115)
PCOLS = {(0, 0, 0), (248, 128, 0)}


def pshot(place):
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_prefinish.state'), 'rb').read()))
    p.button_press('a')
    for f in range(PFRAME):
        p.memory[0xC52B] = place
        p.tick(1, f == PFRAME - 1)
    im = p.screen.image.convert('RGB').crop(PBOX)
    p.stop(False)
    return im


def places():
    gbpodium.prefinish()
    ref, at = pshot(5), []
    for k in (1, 2, 3):
        im = pshot(k)
        mask = Image.new('L', im.size)
        mask.putdata([255 if a != b and a in PCOLS else 0 for a, b in zip(im.getdata(), ref.getdata())])
        bb = mask.getbbox()
        assert bb, k
        rgba = im.copy()
        rgba.putalpha(mask)
        rgba.crop(bb).save(os.path.join(OUT, 'place%d.png' % k))
        at.append([PBOX[0] + bb[0], PBOX[1] + bb[1]])
    json.dump(at, open(os.path.join(OUT, 'places.json'), 'w'))
    print('gbcount: places at %s' % at)


def main():
    os.makedirs(OUT, exist_ok=True)
    p = PyBoy(gbrace.ROM, window='null', sound_emulated=False)
    p.set_emulation_speed(0)
    p.load_state(io.BytesIO(open(os.path.join(gbrace.BUILD, 'gb_race.state'), 'rb').read()))
    p.memory[0xC1A0] = 6
    p.register_file.PC = 0x3DB8
    ref, frames, seq, seen = None, [], [], {}
    for f in range(LAST):
        p.tick(1, f >= REF)
        if f < REF:
            continue
        im = p.screen.image.convert('RGB').crop(BOX)
        if f == REF:
            ref = im
            continue
        if f < FIRST:
            continue
        mask = ImageChops.difference(im, ref).convert('L').point(lambda v: 255 if v else 0)
        bb = mask.getbbox()
        if not bb:
            seq.append(-1)
            continue
        rgba = im.copy()
        rgba.putalpha(mask)
        rgba = rgba.crop(bb)
        key = (bb, rgba.tobytes())
        if key not in seen:
            seen[key] = len(frames)
            rgba.save(os.path.join(OUT, 'f%d.png' % len(frames)))
            frames.append([BOX[0] + bb[0], BOX[1] + bb[1]])
        seq.append(seen[key])
    p.stop(False)
    json.dump({'frames': frames, 'seq': seq, 'go': GO - FIRST}, open(os.path.join(OUT, 'count.json'), 'w'))
    print('gbcount: %d frames, %d images' % (len(seq), len(frames)))
    places()


if __name__ == '__main__':
    main()
