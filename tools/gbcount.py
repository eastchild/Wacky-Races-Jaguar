"""GB race start countdown ("3", "2", "1" growing, then the flag) -> build/gbcount/: fN.png (RGBA,
cropped to its pixels) and count.json {frames: [[x, y] per unique image], seq: [image or -1 per GB
frame from the first digit], go: frame of the start}. From gb_race.state, the ARCADE course 1 is
restarted (scene 6, as tools/gbtracks.py), no button held: the scene stays still, so the countdown
= the pixels that differ in BOX from the frame REF (before the "3"). Measured: "3" frames 747-808
(grows for 30 frames), "2" 809-870, "1" 871-932, start 933, the flag sweeps 949-960."""
import io, json, os
from PIL import Image, ImageChops
from pyboy import PyBoy
import gbrace

OUT = os.path.join(gbrace.BUILD, 'gbcount')
REF, FIRST, GO, LAST = 730, 747, 933, 961
BOX = (56, 32, 160, 100)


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


if __name__ == '__main__':
    main()
