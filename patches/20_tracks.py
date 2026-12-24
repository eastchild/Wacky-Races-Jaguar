"""The 9 Wacky Races courses in Super Burnout's track slots (8, plus a 9th): the road layout
(curves) of a GB course on the scenery of a Burnout track.

Burnout track file (entry +32 of the track table $6e1c6, stride $56; loaded at $151874; its
packed size header is the lap length in bytes, $20c0): one 4-byte entry per 32 position units:
word road texture row (rows >= $3c8 are skid-mark copies), byte slope (sums to 0 over a lap),
byte curvature (heading change; sums to +-8192 = one turn over a lap). The curvature also
drives the physics. Minimap: 64x64 4 bpp image (entry +36, colour $d road, $e border) and
357 (x, y) pixels (entry +$4e, raw, copied to $b015c), one per 64 entries (so <= 22848 entries).
GB course: segments of 120 steps (tools/gbtracks.py); segment byte 0 = curve descriptor (bit 7:
other side) -> profile per step (ROM 3F:7AA0 table, 0 straight, peaks 30/40/60). The GB courses
do not close (pseudo-3D only): left and right turns are scaled by 1 -+ e so that the lap is one
turn; straights stay straight. Slopes: the GB hills (hills()). Texture rows: the GB road texture tile
(rows 0..P-1, see roadtex), row = entry % P (no Burnout start chequer).
Position-based data (in entries) of the Burnout track, stretched to the new length: 2P roadside
objects (+56: 6-byte (position, type, vertical offset, x), $ffff end) and the sound zones (module
table $e5e6: 16-byte (start, end, ...) lists ending with end 99999).
1P objects (+52) = the GB course's: each segment's byte 2 selects an object stream in the GB ROM
(31:4078: step, palette, image, x, kind; see roadside()). One type per (frame, palette) of the course:
descriptors appended to the descriptor list (10_cars leaves spare entries), pointing into the
GFX file (+24, loaded at $a3960; the loads of +16/+20/+28 are removed and Burnout's pre-scaling
list $6dad8 emptied, so GFX and the objects file (moved there) may use $a3960-$acc60). Bitmaps:
the GB frame at x1, 4 bpp, in CLUT blocks 13/7 (colours written into the track palette +$52);
no collision yet (descriptor +32/+36 = 0, as Burnout's overhead banners).
Scenery: the GB panorama is the horizon (+40, see HOR), the sky (+44) a plain GB sky colour; the
track palette (+$52) gets the panorama's colours (blocks 9-11), the objects' (13, 7) and the sky's
(block 12). RAM: horizon $130670 (taller), sky after it, below the song data $168ca6; the track
file moves to $4854c (Burnout's static object bitmaps). Opponents' path (+48, at
$afd78: (position, x, speed) longs, first long = byte offset of the racers' first point): one
point per 200 entries, x = the Burnout path's at that place, speed from the coming curves.
9th slot: the race module's per-track tables (track table, init/frame routines $6e476/$6e496,
sound zones $e5e6, opponents' speeds $c0b0 (3 difficulties x 16 bytes, stride $80 -> $90)) are
9-entry copies in the cart; the title module's track choice $2052 wraps at 9 and track 8's records
live at $2100 (src/track9.s). The track select / results modules ($9dd9b0 / $9e11cc) are never
loaded since the GB menus (boot loop: $20ae = 0, $20ba = $204c 0 or 3): left unpatched."""
import itertools, json, math, os, struct
from collections import Counter
from PIL import Image
import sbunpack, gbobjects, drisc

RACE = 0x99e4b0
TABLE, STRIDE = 0x6e1c6, 0x56
MENU = 0x994e08  # title/menus module
X9 = 5  # Burnout track whose scenery, sounds, opponents' speeds and routines the 9th slot uses
# Burnout track of each slot (road textures, routines, sounds, opponents' speeds). Not 1 and 2: their
# per-frame routines fade the whole palette to night (the GB courses are daytime).
ASSETS = [0, 6, 7, 3, 4, 5, 6, 7, X9]
COURSES = [0, 1, 2, 3, 4, 5, 6, 7, 8]  # GB course of each slot (tools/gbtracks.py NAMES)
STEP = 0.85  # Burnout entries per GB step (the longest course must fit 22848 entries)
GAIN = 14 / 60  # Burnout curvature per GB profile unit (GB peak 60 -> 14, Burnout peaks 6-18)
import gbrace
GBROM = gbrace.ROM
# GB objects (ROM streams, placed by segment byte 2) replace Burnout's
GFX, GFX_END = 0xa3960, 0xacc60  # per-track file (entry +24): descriptors, OP templates, bitmaps
# GB panorama as the horizon (8 bpp, 1280 px = 360 degrees, bottom on the road horizon): its 94
# rows (GB lines 0-93, down to the road: tools/gbscenery.py) stretched to H, its width to 640 + its
# mirror; colours in blocks 9-11 (only Burnout's horizons use them) and block 12 past the sky's 193. The sky (above the horizon) becomes plain: every pixel 1, its
# record ($23d6c, flags $23d7c) switched from block 8 (colours set and faded by the tracks' init
# routines) to block 12, entry 193 = the GB sky's top colour.
# H: 150 (94 GB rows x1.6; the screen's GB scale is x1.66), the horizon up to the HUD bitmap
# (40_hud.py: $160000, then hud.s / road.s variables). JagMCP's GPU once stalled for good with 140
# (73 rows then) in a busy scene, not Virtual Jaguar (104 was used until 2026-12-02).
# shortcut: re-check on real hardware (OP load)
HOR, H = 0x130670, 150
# the race ISR's sky lines ($f6 - [$f03ff8] = 79: measured in Virtual Jaguar, a diagnostic ROM with
# the BG table's entry numbers as colours) and the flat road's 1-3 line gap under the horizon
SKYL, SKYG = 0xf6 - 79, 3
HUDRAM = 0x160000
# the sky moves to $120000-$12c800: zero during races, referenced by no race code (68000, GPU, DSP;
# checked 2026-12-02); it followed the horizon and overlapped the HUD once H grew
SKYNEW = 0x120000
MUSIC = 0x168ca6  # song data read by the DSP (order list, patterns), up to the samples at $180268
SKY, TRK = 0x145070, 0x151874  # Burnout's sky and track file (moved: SKYNEW, TRKNEW)
# The track file moves to Burnout's static object bitmaps (unused: Burnout's objects are gone).
# Some tracks' init routines darken $4e028-$579e8 there (night): pointed at $b0426 (free now).
TRKNEW, STATIC_END = 0x4854c, 0x66c30
NIGHT = (0xfc32, 0xfc3c, 0xfe04, 0xfe0e, 0x10484, 0x1048e, 0x104bc, 0x104c6, 0x1057c, 0x10586, 0x105b4, 0x105be)
HORCOLS = list(range(144, 192)) + list(range(194, 208))  # (193: the sky's colour)
SKYFLAGS, SKYBLOCK = 0x23d7c, 12
SKYREFS = (0x8218, 0x822c, 0x826e, 0x83aa)  # 68000 operands pointing into the sky
TRKREFS = (0x8336, 0x848a, 0x93fc, 0x962e, 0x9cbe, 0xb366, 0xb3e0, 0xb41c, 0xb4e8, 0xb504, 0xb5aa, 0xb632, 0xb64e)
TRKGPU = (0x122e4, 0x12352, 0x12386, 0x1241e, 0x128f2, 0x132ac, 0x1331a, 0x1334e, 0x133e6, 0x1399e)  # 1P, 2P (swapped)
PRESCALE = 0x6dad8  # descriptors whose frames ($1c) $e840 pre-scales at race start (from the GFX area)
LOADS = (0x80ae, 0x80b6, 0x80c6)
OBJREFS = (0x842c, 0x9306, 0x93ca, 0xbed2)  # 68000 `#$b0426`: objects file load and racers' +$3c pointers
GPUREFS = (0x12464, 0x1342c)  # GPU 1P / 2P `movei #$b0426` (immediate word-swapped)  # loader pairs of entries +16, +20, +28 (removed: GFX may grow over them)
# CLUT blocks of the objects: 13 = Burnout's 4 bpp objects', 7 = no racer's (15 and 14: HUD, 8: sky)
# shortcut: Burnout's horizons also use a few of their colours (<= 1153 pixels), until the GB horizon
BLOCKS = (13, 7, 14)  # 14: Burnout's HUD greys/reds (its HUD bitmap is replaced by the GB HUD)
GBR = open(GBROM, 'rb').read()
# GB object kinds with a contact (01:5137 handlers): 5 CHECK POINT (ARCADE / ENDURANCE courses, on passing),
# 1 W bonus, 2 bonus pyramid, 3 parked vehicle, 4 bushes, 7/8 bridge posts, 9 ramp (6 FINISH = the
# end of the course here, Burnout's line) -> contact half-width in GB lateral units (01:53e8 window,
# car at C1E6 = -x; the GB car's C1E6 spans +-88). patches/50_road.py does the contacts.
# Course sets: 'course' = the TIME TRIAL courses, 'arcade' = ARCADE's own, 'endurance' =
# ENDURANCE's own, 'championship' = CHAMPIONSHIP's (the course roads, other bonus objects)
# (tools/gbtracks.py); course index = slot + 9 * set (road.s sidx, set = $2152, gbmenu go).
SETS = ('course', 'arcade', 'endurance', 'championship')
# GB projectiles (items 5-7, 8-10; 0:0ec0): image tables 31:56e0 / 31:5701 -> bank $1b largest frames,
# drawn in OBJ palette 6 (the HUD's, per line): colours read on the screen (value 1 orange, 2 blue-grey, 3 black);
# then the opponents' shots (0:0d4a, the same palette): road.s kind 2 = ESK 1 = the stun (the car slides) =
# the OIL SLICK 1b:70d5, kind 3 = ESK -1 = the explosion = the BOMB 1b:7131 (user 2026-12-06, played on
# the GB: oil slides, bomb stops; they were swapped)
# (shortcut: the variants 31:57a6 / 57c7 of the courses with FF97 = 1 / $ff, New York / Michigan, not used)
MISS = [(0x1b, 0x6dee, -1), (0x1b, 0x6ea1, -1), (0x1b, 0x70d5, -1), (0x1b, 0x7131, -1)]


def opal(pal):
    if pal >= 0x100:  # FADE courses: table 2E:7337
        return gbobjects.palette(pal & 0xff, 0x7337)
    return [(0, 0, 0), (248, 128, 0), (88, 96, 144), (0, 0, 0)] if pal < 0 else gbobjects.palette(pal)


# 6 FINISH: half-width 0 = no contact; listed so road.s can hide it before the line (at entry n - 1 it
# stood right ahead of the grid; the GB shows no banner at the start)
ROADK = {5: 0x7f, 1: 0x18, 2: 0x18, 3: 0x24, 4: 0x1c, 6: 0, 7: 0x14, 8: 0x14, 9: 0x1c}
# Descriptor scale (32 = 1.0) of a GB pixel. The GPU's OP scale = sat8(distance * SC >> 15 - 4) + 4
# has 8 bits: near objects with a big SC reach 256 -> HSCALE 0 and the OP never ends the line (the
# bus locks: JagMCP's GPU stalls, black/plain screen). 260 and 252 hung; $e0 = Burnout's biggest.
# GB size (2026-11-30): a GB pixel of an object = a GB pixel of a car: the cars are GB frames x2
# drawn with the racers' descriptor scale $28, so SC = 2 x $28 (it was $e0: objects ~2.8x too big,
# a W as wide as a car instead of half; the big roadside ones spread onto the road).
SC = 2 * 0x28
# Ground and road colours (src/roadcol.s replaces $fa2a). Burnout: the road is ONE 16 bpp scaled
# bitmap whose line the GPU's raster ISR switches per screen line to a row of $6ef60 (968 rows x 88
# px: 6 px shoulder/kerb, road with edge lines at px 7/80, 6 px shoulder); beyond it the BG colour
# shows, set per line by the ISR from the GPU's line records (+12: was hue ($afd6c) + brightness
# falling with distance). Now: the GB road texture in rows 0..P-1 (shoulders transparent), and the
# record's BG = GROUND[line index r14] (a GPU table). The sky's BG table (+60) = the ground's main colour.
# GROUND moved to $100000 (one bit: the GPU adds it with bset #20; free in races: Burnout's pre-scaled
# frames buffer, emptied (PRESCALE); the menus' racer select uses it, refilled at every race start)
ROWS, GROUNDRAM = 0x6ef60, 0x100000
HILLK, HILLLEAD = 1.0, 50  # GB hills -> Burnout slopes (hills())
ROADROWS = 0x3c8  # road buffer rows for the road and bridge tiles (rows >= $3c8: Burnout's skid marks)
ROADLINES = 105  # Burnout road lines on a flat track (horizon line $68)
GB_G0, GB_GV = 94, 135  # GB ground: first line, last line not covered by the road at x=0
GPUBG = (0xf03960, 0xf03ce8)  # the two record writers' BG computations (11 instructions each)
# GB road texture (roadtex): Burnout projection measured in a race (line records): hs = BK/(d+BD0)
# for a distance d in position units (32 per entry), bottom line hs = BHS. GB lines sampled.
BK, BD0, BHS = 101600, 117, 190
EDGE = 0xd800  # lateral scale: racer +$28 = +-EDGE <-> GB C1E6 = -+88 (road.s contacts, LAT)
# racers' lateral limit (src/gpuedge.s): the car's outer side at the road edge. Was EDGE (tuned on
# screen while the cars were drawn ~50 px right of their place, 10_cars.py): centred, the car went
# half over the left edge
CLAMP = 180 << 8
CURVK = 1400  # x shift of the car sprite per curvature unit (tuned on screen, slot 3)
PACE = 2  # racers move 1 / 2^PACE as far per frame (GB pace, see apply; road.s turbo: same)
# GB perspective (user 2026-11-30; measured on the 16 frames by distance of the GB banners, 31:58ae):
# road width rho = C / (C + D) at D steps ahead of the car (C = GBC steps), and the road ends where
# objects spawn, GBD steps ahead (rho 0.2; the panorama sits right above). The GPU 1P perspective
# table ($17fa0: per depth step (distance ahead of the camera = the player's position, position
# units; road / object scales), 420 steps up to 13313, then a 0) keeps its scales; its distances
# become the GB's for the same scale relative to the car's step (where racers were drawn: $12c),
# capped GBD steps past the car (persp()). Racers' draw offset, roadtex follow. (A first version
# divided the distances by 4: horizon at the GB's depth but mid-distance objects 2x too small.)
GBC, GBD, PERSPTAB, PERSPN = 30, 120, 0x17fa0, 420
SURF = (0, 1, 2, 3, 6, 7, 8)  # locations with a special surface drawn (bridges(), tools/gbsurface.py): type 2
# bridges / crossings (0 3 6 7), 4 Hawaii's lava flows, 3 Alaska's ice, 1 Mississippi's river (all but NY / Michigan)
BRIDGED = (0, 3, 6, 7)  # type 2: the road has other rows on the surface (the planks: roadtex of the GB shot);
# on the river / lava / ice the GB keeps its road rows and only recolours them (roadpal's palettes)
CROSS = (3, 7)  # ground under the surface from the GB screen (roadtex's ground column), not from the
# water's band ramp: Nevada's level crossing (rails across the whole width), Missouri's chasm (black;
# the ramp, sampled at one line, mixed in the cliffs' browns)
# Missouri: the GB's planks pass the car every ~8.4 GB steps (PyBoy, frame by frame) but its bridge is
# not drawn in the road's perspective (the near plank spans 8 entries of the unprojected shot), so one
# plank per 7 entries built from the shot's rows (offsets j, near to far): the near edge's shade (j 22),
# the grey body (9 11 13), the light far edge (15), the gap with its posts (16 19)
PLANKS = {3: (22, 9, 11, 13, 15, 16, 19)}
# New York / Michigan (tools/gbroadpal.py 'lines'): the GB shades their road by SCREEN LINE (a depth
# gradient: Michigan light far / dark near, New York black far / grey near), not by the course: the
# tile is indexed against each line's palette and road.s shade rewrites every frame the row words of
# the DEPTHJ entries from the camera: row = e % P + P x (palette of the GB line drawing offset j)
DEPTHJ = 112
# GB FF97 courses (New York's night, Michigan's fog; 2E:6F84, 0:110b, 0:32d0): the scene fades with
# depth to this colour. Objects: palette number = the stream's (a multiple of 16) + a level 0-15 by
# distance (15 = near, PyBoy) in table 2E:7337 (they were drawn from 2E:71E1: black); here at 15
# (shortcut: objects keep their near colours at every distance, no CLUT room for levels). Ground:
# road.s shade fades it per half entry offset as the road (fade(): from the road's line palettes)
FADE = {4: (0, 0, 0), 5: (248, 248, 248)}


def fade(k, lpal):
    """FADE course k: per GB line, the share of the full colour left (its road palette's distance to the
    FADE colour against the nearest line's)."""
    t = FADE[k]
    d = lambda pal: sum(abs(c - tc) for col in pal for c, tc in zip(col, t))
    return {y: min(1.0, d(q) / d(lpal[143])) for y, q in lpal.items()}


# Objects' fade by distance on FADE courses (GB: level 0-15 of table 2E:7337 by distance): 2 bpp
# bitmaps of GB colour indexes 1-3, one 3-colour CLUT slot (offset o, a multiple of 4: entries
# o+1..o+3; 2 bpp INDEX = o / 2, as racer 7's; in 4 bpp the OP ignores INDEX's low bits) per
# (palette, level); the GPU picks a type's variant by its OP scale (gpufade below). Slots:
# the object blocks, then entries 5-7 / 9-11 of the racers' blocks (2 bpp cars: entries 1-3;
# racer 7 = block 0's 5-7; 13-14 Burnout's flash)
FSLOTS = [16 * b + 4 * i for b in BLOCKS for i in range(4)] + [16 * b + o for b in range(1, 7) for o in (4, 8)] + [8]


FB = 65  # OP scale buckets (scale >> 2; the scale is 4-259)


def olevels(m0):
    """GB level (0-15) per OP scale bucket. GB: level = the frame index = 1 + 2 * d / 7.5 (max 15), d =
    0 (spawn, horizon) .. $78 (at the car) GB steps (PyBoy: C6xx frames x C801 palettes); here per
    step of the perspective table (line scale r19 -> the objects' OP scale, distance from the car)."""
    t = struct.unpack('>%dH' % (3 * PERSPN), m0[PERSPTAB - 0x8000:PERSPTAB - 0x8000 + 6 * PERSPN])
    new, car = PMAP[0], PMAP[2]
    got = {}
    for i in range(PERSPN):
        r23 = min(255, max(0, (t[3 * i + 2] * SC >> 15) - 4)) + 4
        d = 120 - (new[i] - car) / (32 * STEP)
        got.setdefault(r23 >> 2, []).append(min(15.0, max(0.0, 1 + 2 * d / 7.5)))
    lv, out = 0, []
    for b in range(FB):
        if b in got:
            lv = round(sum(got[b]) / len(got[b]))
        out.append(15 if b > max(got) else lv)
    return out
GRIDDIV = 4  # starting grid gaps / 4: the field in view ahead of the player (who starts last)
# (the GPU line loop stops at the cut: see apply)
# Objects' x per GB lateral unit (measured (x-88)/(y-110); a stream x is -48 x that). The GPU draws
# an object at x/2 * scale from the road centre and a racer at -(+$28 >> 8) * scale, and the GB car
# spans C1E6 = +-88 (Right = +) where ours spans +-EDGE (Right = -): an object at GB x sits where
# the car at C1E6 = -x touches it. (Was 1000: objects 4x too far out.)
LAT = 48 * EDGE / (88 * 128)
TEX_NEAR, TEX_FAR = 135, 104


def persp(m0):
    """GB perspective (see GBC) -> (new distances, original distances, racers' draw offset) of the
    420 steps of the table, from the original race module m0."""
    t = struct.unpack('>%dH' % (3 * PERSPN + 3), m0[PERSPTAB - 0x8000:PERSPTAB - 0x8000 + 6 * PERSPN + 6])
    assert t[0] == 0 and t[3 * (PERSPN - 1)] == 13313 and t[3 * PERSPN] == 0  # last step, end
    old, sc = [t[3 * i] for i in range(PERSPN)], [t[3 * i + 2] for i in range(PERSPN)]
    ic = next(i for i in range(PERSPN) if old[i] >= 0x12c)  # the car's step
    cu = GBC * 32 * STEP  # units: 32 per entry, STEP entries per GB step
    car = round(cu * (1 - sc[ic] / sc[0]))
    new = [min(round(cu * sc[ic] * (1 / sc[i] - 1 / sc[0])), car + round(GBD * 32 * STEP)) for i in range(PERSPN)]
    return new, old, car


def L(m, a):
    return struct.unpack('>I', m[a - 0x8000:a - 0x7ffc])[0]


def profiles():
    """GB curve descriptors: 10 x 120 profile values (WRAM D000 copy of ROM 3F:7AA0)."""
    rom = open(GBROM, 'rb').read()
    base = 0x3f * 0x4000 + 0x3aa0
    ptr = [rom[base + 2 * i] | rom[base + 2 * i + 1] << 8 for i in range(10)]
    return [rom[base + p - 0xD000:base + p - 0xD000 + 120] for p in ptr]


def segments(k, name):
    """GB course k's segment list (tools/gbtracks.py: name 'course' or 'arcade') -> (segments, steps):
    the race is one pass up to the FINISH (kind 6) object, the Burnout line (laps = 1)."""
    d = open(os.path.join(ROOT, 'build', 'gbtrack', '%s%d.bin' % (name, k)), 'rb').read()
    segs = [d[i:i + 4] for i in range(0, len(d), 4)]
    end = next(120 * (i + 1) + o[0] for i, sg in enumerate(segs) if sg[2] for o in stream(sg[2]) if o[4] == 6)
    return segs, end


def course(k, desc, name):
    """GB course k -> signed profile per step, up to the FINISH."""
    segs, end = segments(k, name)
    out = []
    for s in segs[:end // 120 + 1]:
        sg = -1 if s[0] & 0x80 else 1
        out += [sg * v for v in desc[s[0] & 0x7f]]
    return out[:end]


def hills(k, name, n):
    """GB hills (segment byte 1; tools/gbhills.py: the GB scrolls its road region up by O GB lines,
    O by hill phase and step) -> Burnout slope per entry (track file byte 2: height per entry; the
    GPU projects the road from the heights, with no camera pitch): the slope at GB step x is
    HILLK * O(x - HILLLEAD), so the road seen ahead (~HILLLEAD steps) climbs while the GB view goes
    up. Entry e = GB step e / STEP (the car's step, as the objects'). The track loops (one pass, but
    the grid sits behind the line): the slopes' sum is brought back to 0 on flat entries."""
    prof = json.load(open(os.path.join(ROOT, 'build', 'gbhills.json')))
    segs, _ = segments(k, name)
    O = lambda x: prof.get(str(segs[x // 120][1]), [0] * 120)[x % 120] if 0 <= x // 120 < len(segs) else 0
    sl = [max(-32, min(32, round(HILLK * O(int(e / STEP) - HILLLEAD)))) for e in range(n)]
    flat = [e for e in range(n) if sl[e] == 0]
    tot = sum(sl)
    for i, e in enumerate(flat):  # spread -tot over the flat entries
        sl[e] = -tot * (i + 1) // len(flat) - (-tot * i // len(flat))
    assert sum(sl) == 0 and all(-32 <= v <= 32 for v in sl), (k, name, tot)
    return sl


def curvature(prof, n):
    """n Burnout curvature bytes summing to +-8192 from the GB profile per step."""
    v = [prof[min(int(i / STEP), len(prof) - 1)] * GAIN for i in range(n)]
    pos = sum(x for x in v if x > 0)
    neg = -sum(x for x in v if x < 0)
    target = 8192 if pos >= neg else -8192
    e = (target - (pos - neg)) / (pos + neg)  # right turns x (1+e), left x (1-e)
    v = [x * (1 + e) if x > 0 else x * (1 - e) for x in v]
    out, acc, prev = [], 0.0, 0
    for x in v:
        acc += x
        r = round(acc)
        out.append(r - prev)
        prev = r
    out[-1] += target - prev
    assert sum(out) == target and max(map(abs, out)) < 128
    return out


def minimap(curv):
    """-> (64x64 4 bpp image, 357 x 2 bytes path) from the curvature (closed by spreading the gap)."""
    n = len(curv)
    h, x, y, pts = 0, 0.0, 0.0, []
    for c in curv:
        pts.append((x, y))
        h += c
        x += math.cos(h * 2 * math.pi / 8192)
        y += math.sin(h * 2 * math.pi / 8192)
    pts = [(px - x * i / n, py - y * i / n) for i, (px, py) in enumerate(pts)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    s = 56 / max(x1 - x0, y1 - y0)
    ox, oy = (64 - (x1 - x0) * s) / 2, (61 - (y1 - y0) * s) / 2
    pix = [(int(ox + (px - x0) * s), int(oy + (py - y0) * s)) for px, py in pts]
    g = [[0] * 64 for _ in range(64)]
    for px, py in pix:
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                if 0 <= px + dx < 64 and 0 <= py + dy < 64 and not g[py + dy][px + dx]:
                    g[py + dy][px + dx] = 0xe
    for px, py in pix:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            if px + dx < 64 and py + dy < 64:
                g[py + dy][px + dx] = 0xd
    img = bytes(g[r][c] << 4 | g[r][c + 1] for r in range(64) for c in range(0, 64, 2))
    path = [pix[min(i * 64, n - 1)] for i in range(357)]
    return img, bytes(b for p in path for b in p)


def objects(old, n, no):
    """Roadside objects: positions stretched no -> n entries."""
    out = bytearray(old)
    for i in range(0, len(out) - 5, 6):
        p = struct.unpack('>H', out[i:i + 2])[0]
        if p == 0xffff:
            break
        out[i:i + 2] = struct.pack('>H', p * n // no)
    return bytes(out)


PATHMAX = 0xb015c - 0xafd74  # the opponents' path file's RAM: the minimap's path follows


def path(old, curv, no):
    """Opponents' path for the new curvature (see the docstring)."""
    n = len(curv)
    pts = [struct.unpack('>iii', old[i:i + 12]) for i in range(4, len(old) - 11, 12)]
    start = pts[struct.unpack('>I', old[:4])[0] // 12][0]  # Burnout: ~1000 entries before the line
    lap = [p for p in pts if p[0] < no]
    out = []
    for i in range(0, n, 320):  # (200: too long for the longest courses, see PATHMAX)
        x = max((p for p in lap if p[0] * n // no <= i), default=lap[0])[1]
        c = max(abs(v) for v in curv[i:i + 400]) if i < n else 0
        out.append((i, x, int(5120 - 2080 * min(1, c / 14))))
    out += [(p[0] - no + n, p[1], p[2]) for p in pts if p[0] >= no]  # past the line (ends with far points)
    first = next(j for j, p in enumerate(out) if p[0] >= start - no + n)
    data = struct.pack('>I', 12 * first) + b''.join(struct.pack('>iii', *p) for p in out)
    assert len(data) <= PATHMAX, len(data)  # its end overwritten: a racer read a wild point, divided by 0 (race hung)
    return data


def zones(m, b, n, no):
    """Sound zones of Burnout track b (module table $e5e6), stretched."""
    a, out = L(m, 0xe5e6 + 4 * b), b''
    while True:
        s, e = struct.unpack('>ii', m[a - 0x8000:a - 0x7ff8])
        out += struct.pack('>ii', s * n // no, e if e == 99999 else e * n // no) + m[a - 0x7ff8:a - 0x7ff0]
        a += 16
        if e == 99999:
            return out


def stream(v):
    """GB object stream of pattern v (31:4078[v]): 6-byte entries (step, palette number, image, x,
    KIND << 4) until step >= $78 -> [(step, palette, image, x signed, kind)]."""
    rd = lambda a: GBR[0x31 * 0x4000 + a - 0x4000]
    p, out = rd(0x4078 + 2 * v) | rd(0x4079 + 2 * v) << 8, []
    while rd(p) < 0x78:
        st, pal, lo, hi, x, kd = (rd(p + i) for i in range(6))
        out.append((st, pal, lo | hi << 8, x - 256 if x > 127 else x, kd >> 4))
        p += 6
    return out


def image(img):
    """GB image table (bank $31): bank, 16 frame pointers by distance -> (bank, largest frame)."""
    a = 0x31 * 0x4000 + img - 0x4000
    return GBR[a], GBR[a + 31] | GBR[a + 32] << 8


def roadside(k, n, name):
    """GB course k's objects on a lap of n entries -> (objects [(entry, combo, x, kind, GB x)], combos)
    where combo = (bank, frame, palette number): every entry of the segments' streams (byte 2),
    roadside (kind 0, x = +-$70) and on-road ones, lateral -x/48. An entry of segment s at step p
    spawns at the horizon then travels distance 0-$78 (= one segment) to the car: it passes the
    car at segment s + 1, step p (measured in PyBoy; was placed one segment early before),
    image = the largest frame. (tools/gbobjects.py's measurement, used before, gave the on-road
    objects other objects' frames and does not cover the ARCADE courses' patterns.)"""
    segs, end = segments(k, name)
    objs = []
    for s, sg in enumerate(segs):
        for st, pal, img, x, kd in stream(sg[2]) if sg[2] else []:
            e = int((120 * (s + 1) + st) * STEP)
            if kd == 6:  # the FINISH banner sits on the course's end = Burnout's line: its last entry
                e = min(e, n - 1)
            if e < n:
                objs.append((e, image(img) + (0x10f | pal if k in FADE else pal,), round(-x * LAT / 48), kd, x))
    return objs, sorted({o[1] for o in objs} | set(MISS))


def nlev(combos):
    """Levels kept per faded palette, as many as FSLOTS hold (+ the fade colour + the projectiles')."""
    nf = len({c[2] for c in combos if c[2] >= 0x100})
    return min(15, (len(FSLOTS) - 2) // nf) if nf else 0


def fadelv(nl, fl):
    """The nl levels (15 last) closest to olevels' over its buckets (level 0 = the fade colour's slot)."""
    err = lambda ls: sum(min(abs(l - x) for x in (0,) + ls) for l in fl)
    return list(min(itertools.combinations(range(1, 15), nl - 1), key=lambda c: err(c + (15,)))) + [15]


def ntype(combos):
    return len(combos) + (nlev(combos) + 1) * sum(c[2] >= 0x100 for c in combos)


def gfx(combos, ntypes, fl=None, fcol=None):
    """GFX file: ntypes descriptors (40 bytes; past the combos: copies, each with its own template),
    ntypes OP templates (32 bytes, built at race start by $89ee), 4 bpp bitmaps (GB size, anchor at
    the bottom centre); -> (file, [(CLUT entry, colour)], widths). FADE courses (fl = olevels, fcol =
    FADE[k]): after the combos, each faded combo's variants (fade colour, then fadelv's levels, 15
    too: a record's descriptor must keep +28 = 0, Burnout's OP builder takes +28 != 0 as pre-scaled
    frames), and per faded combo an FB-long table (descriptor per OP scale >> 2: gpufade) at its +28."""
    if fl:
        return gfxfade(combos, ntypes, fl, fcol)
    blocks = [[] for _ in BLOCKS]
    where = {}
    # up to 5 GB palettes (3 colours) per block; the projectiles' (pal < 0) last: with no room left,
    # their pixels take the block's nearest colours
    for pal in sorted({c[2] for c in combos}, key=lambda q: (q < 0, q)):
        cols = list(dict.fromkeys(opal(pal)[1:]))
        where[pal] = next((i for i, bl in enumerate(blocks) if len(set(bl) | set(cols)) <= 15), None)
        if where[pal] is None:  # shortcut: nearest colours; a 4th block if a course needs it
            if pal >= 0:
                print('20_tracks: no CLUT room for GB palette %d: nearest colours' % pal)
            where[pal] = 0
        else:
            blocks[where[pal]] += [c for c in cols if c not in blocks[where[pal]]]
    desc, bms = [], b''
    at = GFX + 72 * ntypes
    for b, p, pal in combos:
        n, t, offs = gbobjects.frame(b, p)
        x0, x1 = min(o[1] for o in offs), max(o[1] for o in offs) + 8
        w = -(-2 * max(-x0, x1) // 16) * 16  # phrases of 16 pixels, centred on the anchor
        im = gbobjects.image(b, p, opal(pal))
        c = Image.new('RGBA', (w, im.height))
        c.paste(im, (w // 2 + x0, 0))
        bl = blocks[where[pal]]
        near = lambda q: min(range(len(bl)), key=lambda j: sum((u - v) ** 2 for u, v in zip(bl[j], q)))
        px = [1 + (bl.index(q[:3]) if q[:3] in bl else near(q[:3])) if q[3] else 0 for q in c.getdata()]
        desc.append((at + len(bms), w // 16, BLOCKS[where[pal]], im.height))  # shortcut: parts below the anchor stand on the road
        bms += bytes(px[i] << 4 | px[i + 1] for i in range(0, len(px), 2))
    desc_blank = (at + len(bms), 1, 0, 1)  # the last type: 16 transparent pixels (a picked-up bonus)
    bms += bytes(8)
    out = b''
    for i in range(ntypes):
        bm, wp, blk, h = desc_blank if i == ntypes - 1 else desc[i % len(desc)]
        out += struct.pack('>HHIHHHHIIHHIII', 0, 0, bm, 0, 2, wp, 0, 0x8000 | blk * 8 << 6, GFX + 40 * ntypes + 32 * i,
                           h, SC, 0, 0, 0)
    out += bytes(32 * ntypes) + bms
    return out, [(16 * blk + 1 + j, c) for blk, cols in zip(BLOCKS, blocks) for j, c in enumerate(cols)], [d[1] * 16 for d in desc]


def gfxfade(combos, ntypes, fl, fcol):
    lv = fadelv(nlev(combos), fl)
    tri = lambda pal: tuple(opal(pal)[1:])
    slots = {}  # colours (3) -> CLUT offset
    use = lambda t: slots.setdefault(t, FSLOTS[len(slots)]) if t not in slots else slots[t]
    for pal in sorted({c[2] for c in combos if c[2] < 0x100}):  # the projectiles: 4 bpp, a block's start
        assert use(tri(pal)) % 16 == 0
    use((tuple(fcol),) * 3)
    for pal in sorted({c[2] for c in combos if c[2] >= 0x100}):
        for l in lv:
            use(tri(0x100 | (pal & 0xf0) + l))
    assert len(slots) <= len(FSLOTS), (len(slots), len(FSLOTS))
    flags = lambda o: 0x8000 | (o // 2) << 6
    base, var, bms = [], [], b''  # (bitmap offset, phrases, flags, height, table index or None, width, depth)
    for b, p, pal in combos:
        n, t, offs = gbobjects.frame(b, p)
        x0, x1 = min(o[1] for o in offs), max(o[1] for o in offs) + 8
        pw = 16 if pal < 0x100 else 32  # phrase: 16 px in 4 bpp (the projectiles, as on the other courses), 32 in 2 bpp
        w = -(-2 * max(-x0, x1) // pw) * pw
        im = gbobjects.image(b, p, [(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0)])  # colour indexes
        c = Image.new('RGBA', (w, im.height))
        c.paste(im, (w // 2 + x0, 0))
        px = [q[0] if q[3] else 0 for q in c.getdata()]
        at = len(bms)
        if pal < 0x100:
            bms += bytes(px[i] << 4 | px[i + 1] for i in range(0, len(px), 2))
            base.append((at, w // 16, flags(slots[tri(pal)]), im.height, None, w, 2))
            continue
        bms += bytes(px[i] << 6 | px[i + 1] << 4 | px[i + 2] << 2 | px[i + 3] for i in range(0, len(px), 4))
        ts = [(tuple(fcol),) * 3] + [tri(0x100 | (pal & 0xf0) + l) for l in lv]
        base.append((at, w // 32, flags(slots[tri(pal)]), im.height, len(var) // len(ts), w, 1))
        var += [(at, w // 32, flags(slots[t]), im.height, None, w, 1) for t in ts]
    desc = base + var
    assert len(desc) < ntypes, (len(desc), ntypes)
    at = GFX + 72 * ntypes
    tabs = at + len(bms) + 8 + 3 & ~3  # after the bitmaps and the blank's 8 bytes
    levels = [0] + lv  # variant index per level kept: 0 = the fade colour, then lv's
    out = b''
    for i in range(ntypes):
        if i == ntypes - 1 or i >= len(desc):
            bm, wp, fla, h, ti, _, dp = len(bms), 1, 0x8000, 1, None, 16, 2
        else:
            bm, wp, fla, h, ti, _, dp = desc[i]  # OP depth: 1 = 2 bpp, 2 = 4 bpp
        out += struct.pack('>HHIHHHHIIHHIII', 0, 0, at + bm, 0, dp, wp, 0, fla, GFX + 40 * ntypes + 32 * i,
                           h, SC, 0 if ti is None else tabs + 4 * FB * ti, 0, 0)
    out += bytes(32 * ntypes) + bms + bytes(8)
    out += bytes(-len(out) % 4)
    assert GFX + len(out) == tabs
    nb = len(levels)
    for i, d in enumerate(base):
        if d[4] is None:
            continue
        near = [min(range(nb), key=lambda j: abs(levels[j] - l)) for l in fl]  # nearest level kept
        out += struct.pack('>%dI' % FB, *(GFX + 40 * (len(base) + d[4] * nb + j) for j in near))
    return out, [(o + 1 + j, c) for t, o in slots.items() for j, c in enumerate(t)], [d[5] for d in base]


def horizon(k):
    """GB course k's panorama -> (1280 x H 8 bpp horizon, colours of entries HORCOLS, sky colour)."""
    im = Image.open(os.path.join(ROOT, 'build', 'gbscene', 'pan%d.png' % k)).convert('RGB')
    im = im.resize((640, H), Image.NEAREST)
    cols = sorted(set(im.getdata()))
    assert len(cols) <= len(HORCOLS), (k, len(cols))
    px = [HORCOLS[cols.index(c)] for c in im.getdata()]
    rows = [bytes(px[640 * y:640 * (y + 1)]) for y in range(H)]
    sky = max(im.crop((0, 0, im.width, 1)).getcolors())[1]  # top row's main colour (pixel (0,0) can be a cloud)
    return b''.join(r + r[::-1] for r in rows), cols, sky


def rgb16(c):
    """(r, g, b) 8-bit -> Jaguar 16-bit RGB (VARMOD: bit 0 = 1)."""
    r, g, b = (v >> 3 for v in c[:3])
    return r << 11 | b << 6 | g << 1 | 1


def bridges(k, name, n):
    """GB course k's bridges and other special surfaces (segment byte 3, per third: table 01:641c, see
    SURF; logs over water on Arkansas / Oregon, planks over a chasm on Missouri) -> [(first, end)] entries, placed as the
    objects (data step q at the car at q + 120, tools/gbsurface.py); Nevada's type 2 = a level
    crossing, drawn the same way (see CROSS)."""
    if k not in SURF:
        return []
    segs, _ = segments(k, name)
    # the table's 3 bytes are the thirds LAST FIRST (GB-measured 2026-12-13: Hawaii's 0x26 (0, 0, 4)
    # explodes and shows its lava in the segment's first third, Alaska's 0x1c (3, 0, 0) ices the last)
    t = [GBR[0x641c + 3 * sg[3] + 2 - i // 40] != 0 for sg in segs for i in range(120)]
    out, q = [], 0
    while q < len(t):
        if t[q]:
            q1 = next((i for i in range(q, len(t)) if not t[i]), len(t))
            e0, e1 = int((q + 120) * STEP), min(int((q1 + 120) * STEP), n)
            if e0 < e1:
                out.append((e0, e1))
            q = q1
        q += 1
    return out


def shore(k, name, n, brs):
    """GB ground beside the road around the special surfaces: the GB fades it with the road's palettes
    (grass -> river / lava / ice over the surface segments, back after them), so the ground keyed as
    roadpal's palettes (tools/gbroadpal.py 'ground') over the segments with a surface and the first
    third after one, outside the surfaces themselves (their W ramp, tools/gbsurface.py) and only
    where it is not a grass colour (the bands' ramp has those: ~90 KB of runs for the 36 courses
    instead of ~500) -> roadcol runs: (first half entry, count, RGB word) words. A half entry h shows
    data step h / 2 / STEP - 120."""
    gnd = json.load(open(os.path.join(ROOT, 'build', 'gbroadpal', 'pal%d.json' % k)))['ground']
    grass = {tuple(c) for c in json.load(open(os.path.join(ROOT, 'build', 'gbground', 'ramp%d.json' % k)))['ramp']}
    segs, _ = segments(k, name)
    b3 = lambda s: segs[s][3] if 0 <= s < len(segs) else -1
    has = lambda s: 0 <= s < len(segs) and any(GBR[0x641c + 3 * segs[s][3] + t] for t in range(3))
    inside = {h for a, b in brs for h in range(2 * a, 2 * b)}
    col = {}  # zone half entry -> measured colour (None: not measured)
    for h in range(2 * n):
        q = int(h / 2 / STEP) - 120
        s = q // 120
        if q >= 0 and (has(s) or has(s - 1) and q % 120 < 40) and h not in inside:
            c = gnd.get('%d,%d,%d' % (b3(s - 1), b3(s), q % 120))
            if not c or tuple(c) not in grass:
                col[h] = rgb16(c) if c else None
    out, run = [], []
    for h in sorted(col) + [None]:  # per zone (consecutive half entries): unmeasured = the nearest measured
        if run and (h is None or h != run[-1] + 1):
            known = [x for x in run if col[x] is not None]
            for x in run if known else ():
                y = min(known, key=lambda y: abs(y - x))
                if abs(y - x) > 4:  # a stretch never measured (another set's segment pair): the ramp
                    continue
                c = col[y]
                if out and out[-1][0] + out[-1][1] == x and out[-1][2] == c:
                    out[-1][1] += 1
                else:
                    out.append([x, 1, c])
            run = []
        if h is not None:
            run.append(h)
    return b''.join(struct.pack('>3H', *r) for r in out)


def roadpal(k, lens):
    """GB road colours of location k (tools/gbroadpal.py: palettes by previous / current segment byte
    3 and step, else a 40-step ramp) for its courses of every set (lens = entries per set) -> (palettes
    kept (at most ROADPALS(tile rows)), per set the palette number of each entry). Entry e shows data
    step q = e / STEP - 120 (as the objects: the step at the car when the car is at q + 120). Over the
    budget (the road buffer's rows below the skid marks: palettes x tile rows), the nearest palettes
    merge (into the more used one)."""
    r = json.load(open(os.path.join(ROOT, 'build', 'gbroadpal', 'pal%d.json' % k)))
    pals = [tuple(map(tuple, q)) for q in r['palettes']]
    seqs = []
    for name, n in zip(SETS, lens):
        segs, _ = segments(k, name)
        b3 = lambda s: segs[s][3] if 0 <= s < len(segs) else -1
        sq = []
        for e in range(n):
            q = int(e / STEP) - 120
            s = q // 120
            sq.append(r['seg'].get('%d,%d,%d' % (b3(s - 1), b3(s), q % 120)))
        # steps never measured (the GB car skips ~1 step in 2) take the nearest measured entry's
        # palette: the ramp fallback put dirt lines on grey roads and striped the transitions
        known = [e for e in range(n) if sq[e] is not None]
        if not known:
            sq = [r['ramp'][(int(e / STEP) - 120) % 40] for e in range(n)]
        else:
            j = 0
            for e in range(n):
                while j + 1 < len(known) and abs(known[j + 1] - e) <= abs(known[j] - e):
                    j += 1
                if sq[e] is None:
                    sq[e] = sq[known[j]]
        seqs.append(sq)
    return pals, seqs


def palmerge(pals, seqs, keep):
    """Merge the least distinct palettes until keep are left -> (kept palettes, per set the entries'
    numbers among them)."""
    w = Counter(i for sq in seqs for i in sq)
    live = sorted(w, key=lambda i: -w[i])
    to = {i: i for i in live}
    dist = lambda a, b: sum((x - y) ** 2 for ca, cb in zip(pals[a], pals[b]) for x, y in zip(ca, cb))
    while len(live) > keep:
        a, b = min(((a, b) for i, a in enumerate(live) for b in live[i + 1:]),
                   key=lambda ab: dist(*ab) * w[ab[0]] * w[ab[1]] / (w[ab[0]] + w[ab[1]]))
        live.remove(b)  # live is sorted by use: a is used more
        w[a] += w[b]
        for i in to:
            if to[i] == b:
                to[i] = a
    num = {i: n for n, i in enumerate(live)}
    return [pals[i] for i in live], [[num[to[i]] for i in sq] for sq in seqs]


def ground(k, surf=False):
    """GB course k's ground bands: 256 RGB words over one period of 1024 Burnout position units (32
    entries; the GB's is 40 steps = 34 entries), from tools/gbground.py's 40 colours (one per GB step).
    The GPU gives each road line the colour ground[(its absolute distance >> 2) & 255]: the bands
    are fixed in the world and move with the car, as on the GB (they were a still GB snapshot)."""
    ramp = json.load(open(os.path.join(ROOT, 'build', 'gbground', 'ramp%d.json' % k)))['ramp']
    if surf:  # under the bridges (tools/gbsurface.py), else the grass's
        ramp = json.load(open(os.path.join(ROOT, 'build', 'gbsurface', 'water%d.json' % k)))['ramp'] if k in SURF else ramp
    return [rgb16(ramp[i * len(ramp) // 256]) for i in range(256)]


def gbline(k):
    """GB location k's flat race screen (build/gbscene/screenK.png) -> (image, its road edges per line
    TEX_FAR - 2..TEX_NEAR, line(j): the GB screen line drawing Burnout entry offset j from the camera; see
    roadtex)."""
    im = Image.open(os.path.join(ROOT, 'build', 'gbscene', 'screen%d.png' % k)).convert('RGB')
    edges = {}
    for y in range(TEX_FAR - 2, TEX_NEAR + 1):
        xs = [x for x in range(160) if im.getpixel((x, y)) != im.getpixel((0, y))]
        edges[y] = (min(xs), max(xs))
    ys = list(range(TEX_FAR, TEX_NEAR + 1))
    ws = [edges[y][1] - edges[y][0] + 1 for y in ys]
    my, mw = sum(ys) / len(ys), sum(ws) / len(ws)
    a = sum((y - my) * (w - mw) for y, w in zip(ys, ws)) / sum((y - my) ** 2 for y in ys)
    yg = my - mw / a
    def dold(dn):  # the original table's distance of the line now showing distance dn
        if 'PMAP' not in globals():  # 30_menu.py's title road: Burnout's own projection
            return dn
        new, old, _ = PMAP
        for i in range(1, PERSPN):
            if new[i] >= dn and new[i] > new[i - 1]:
                return old[i - 1] + (old[i] - old[i - 1]) * (dn - new[i - 1]) / (new[i] - new[i - 1])
        return old[-1]
    line = lambda j: yg + (143 - yg) * BK / (dold(32 * j + 16) + BD0) / BHS
    return im, edges, line


def roadtex(k, src=None, depth=None, pals=None):
    """GB course k's road unprojected into P Burnout rows (76 road px each, RGB words): row r =
    world entry e with e % P == r. Burnout draws entry offset j (from the camera) at the horizontal
    scale hs = BK / (32 j + 16 + BD0) (measured; the bottom line has hs BHS); the GB line with the
    same relative road width (GB width = a (y - yg), fitted; GB line 143 = Burnout bottom line) is
    sampled between its road edges (j at the line the GB perspective gives it: persp(), PMAP). The
    tile spans GB lines TEX_NEAR (nearest line showing both
    edges) up to TEX_FAR, then repeats. -> (P, rows). With src (tools/gbsurface.py's screen: the car
    at a bridge's start, depth GB steps of it ahead): its pixels between the road's edges, the tile
    limited to the lines up to depth (the bridge's planks) -> (P, rows, j0, gnd): row r shows entry
    offset j (from the camera) with j % P == r for j0 <= j < j0 + P, gnd = per row the screen's
    colour at x 0 (the ground beside the road: Nevada's rails). With pals (the GB road palettes,
    tools/gbroadpal.py: 3 colours, darkest first): rows of colour INDEXES in the palette that best
    matches the sampled GB line (its colours), 3 = any other colour -> (P, rows, that colour) for
    roadcol to recolour per palette; pals = {GB line: palette} (New York / Michigan, see DEPTHJ): each
    line's own palette, a pixel = its nearest colour there."""
    im, edges, line = gbline(k)
    j0 = next(j for j in range(1000) if line(j) <= TEX_NEAR + 0.5)
    j1 = next(j for j in range(j0, 1000) if line(j) < TEX_FAR + 0.5)
    if src:  # rows up to depth GB steps past the car (distance 32 j + 16 from the camera)
        j1 = min(j1, int((depth * 32 * STEP + PMAP[2] - 16) / 32))
        im = Image.open(src).convert('RGB')
        if k not in CROSS:  # over water: the shot's bridge ends where the water beside it does (Oregon's
            # depth reached the far bank: full-width rows of it repeated along the bridge)
            w0 = im.getpixel((0, round(line(j0))))
            j1 = next((j for j in range(j0, j1) if im.getpixel((0, round(line(j)))) != w0), j1)
    p = j1 - j0
    rows, other, gnd = [], Counter(), []
    for r in range(p):
        y = round(line(j0 + (r - j0) % p))
        gnd.append(rgb16(im.getpixel((0, y))))
        xl, xr = edges[y]
        px = [im.getpixel((xl + (x * (xr - xl + 1)) // 76, y)) for x in range(76)]
        if pals is None:
            rows.append([rgb16(c) for c in px])
            continue
        if isinstance(pals, dict):
            pal = pals[min(max(y, min(pals)), 143)]
            rows.append([min(range(3), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, pal[i]))) for c in px])
            continue
        ly = {im.getpixel((x, y)) for x in range(xl, xr + 1)}
        pal = max(pals, key=lambda q: len(ly & set(q)))
        rows.append([pal.index(c) if c in pal else 3 for c in px])
        other.update(c for c in px if c not in pal)
    if src:
        return p, rows, j0, gnd
    if pals is None:
        return p, rows
    return p, rows, rgb16(other.most_common(1)[0][0]) if other else 0


def gpu(op, r1, r2):
    """One GPU instruction word (tools/drisc.py opcode names)."""
    return struct.pack('>H', drisc.OPS.index(op) << 10 | r1 << 5 | r2)


def lea(m, a, old, new):
    """Redirect `lea old.l,aN` at a (operand at a+2) to new."""
    assert L(m, a + 2) == old, hex(a)
    put(m, a + 2, struct.pack('>I', new))


def pick(m, a, reg, old, *ts):
    """`lea old.l,aN` at a -> jsr to a cart stub: aN = ts[$2152] (the course set)."""
    assert m[a - 0x8000:a - 0x7ffa] == struct.pack('>HI', 0x41f9 | reg << 9, old), hex(a)
    ld = lambda t: struct.pack('>HI', 0x41f9 | reg << 9, t)
    # lea t0,aN, then per set i: cmpi.w #i,$2152.w / bne.s +6 / lea ti,aN; rts
    stub = ld(ts[0]) + b''.join(struct.pack('>HHH', 0x0c78, i, 0x2152) + bytes.fromhex('6606') + ld(t)
                                for i, t in enumerate(ts) if i) + bytes.fromhex('4e75')
    put(m, a, struct.pack('>HI', 0x4eb9, cart(stub)))


def table(m, a, stride, slots):
    """9-entry copy of a per-track table at a (entry size stride) -> cart address."""
    return cart(b''.join(m[a - 0x8000 + stride * b:a - 0x8000 + stride * (b + 1)] for b in slots))


def apply(mods):
    global PMAP
    m = mods[RACE]
    m0 = bytes(m)
    PMAP = persp(m0)
    desc = profiles()
    tabs, zts = [b''] * len(SETS), [[] for _ in SETS]
    runs = [(st, slot, b, k) for st in range(len(SETS)) for slot, (b, k) in enumerate(zip(ASSETS, COURSES))]
    lens = [int(len(course(k, desc, SETS[st])) * STEP) for st, slot, b, k in runs]
    side = [roadside(k, n, SETS[st]) for (st, slot, b, k), n in zip(runs, lens)]
    ntypes = max(ntype(c) for _, c in side) + 1  # + the blank type (gfx)
    lst = L(m, 0x8568)  # descriptor list (relocated by 10_cars, spare -1 entries at the end)
    t0 = next(i for i in range(256) if L(m, lst + 4 * i) == 0xffffffff)
    assert all(L(m, lst + 4 * i) == 0xffffffff for i in range(t0, t0 + ntypes + 1)), 'no room in the descriptor list'
    put(m, lst + 4 * t0, struct.pack('>%dI' % ntypes, *(GFX + 40 * i for i in range(ntypes))))
    assert L(m, PRESCALE) == 0x24118
    put(m, PRESCALE, bytes.fromhex('ffffffff'))  # no pre-scaled frames: Burnout's objects are gone
    for a in LOADS:
        assert m[a - 0x8000:a - 0x7ffa] == bytes.fromhex('22d822fc000a'), hex(a)  # move.l (a0)+,(a1)+ / move.l #$a....,(a1)+
        put(m, a, bytes.fromhex('58884e714e714e71'))  # addq.l #4,a0 / nop x3
    ol = olevels(m0)
    gfxs = [gfx(c, ntypes, *((ol, FADE[k]) if k in FADE else ())) for (st, slot, b, k), (_, c) in zip(runs, side)]
    # gpufade: Burnout's pre-scaled frames path (descriptor +28 != 0, scale < 32: $f03aaa) -> +28 =
    # a table of FB descriptors by OP scale r23 >> 2, stored as the sprite record's descriptor
    a = 0x12100 + 0xf039d8 - 0xf03000
    assert m[a - 0x8000:a - 0x7ffe] == gpu('moveq', 16, 21) and m[a - 0x7ff4:a - 0x7ff0] == bytes.fromhex('3aaa00f0'), m[a - 0x8000:a - 0x7fee].hex()
    put(m, a, gpu('move', 23, 21) + gpu('shrq', 2, 21) + gpu('add', 21, 21) + gpu('add', 21, 21) + gpu('add', 21, 22)
        + gpu('load', 22, 22) + gpu('store', 31, 22) + gpu('nop', 0, 0) * 2)
    # the GPU draws an object's LEFT edge at its x (GPU $f03a18-$f03a38: $b4 + road + x * scale = XPOS);
    # our bitmaps are centred on the GB anchor: x - width / 2 in objects units (both ~ distance:
    # screen px per bitmap px = r19 * SC / 2^20, per x unit r19 / 2^16) = x - width * SC / 32
    left = lambda w: w * SC // 32
    objs_at = (GFX + max(len(g[0]) for g in gfxs) + 7) & ~7  # the objects file (GB ones are too big for $b0426)
    for a in OBJREFS:
        assert L(m, a) == 0xb0426, hex(a)
        put(m, a, struct.pack('>I', objs_at))
    for a in GPUREFS:
        assert m[a - 0x8000:a - 0x7ffc] == bytes.fromhex('0426000b'), hex(a)
        put(m, a, struct.pack('>HH', objs_at & 0xffff, objs_at >> 16))
    sky, trk = SKYNEW, TRKNEW
    assert HOR + 1280 * H <= HUDRAM and sky + 640 * 160 // 2 <= HOR, 'horizon / sky overlap'
    assert trk + 4 * (max(lens) + 1000) <= STATIC_END, 'track file too long'
    for a in NIGHT:  # do-while loops: an empty range still processes 16 bytes
        assert L(m, a) in (0x4e028, 0x579e8), hex(a)
        put(m, a, struct.pack('>I', 0xb0426))
    for a in SKYREFS:
        assert SKY <= L(m, a) < TRK, hex(a)
        put(m, a, struct.pack('>I', L(m, a) - SKY + sky))
    for a in TRKREFS:
        assert TRK <= L(m, a) < TRK + 0x1000, hex(a)
        put(m, a, struct.pack('>I', L(m, a) - TRK + trk))
    for a in TRKGPU:
        assert m[a - 0x8000:a - 0x7ffc] == struct.pack('>HH', TRK & 0xffff, TRK >> 16), hex(a)
        put(m, a, struct.pack('>HH', trk & 0xffff, trk >> 16))
    # horizon height 66 -> H: the loader pads nothing (files are H rows), the display clamps at H
    assert m[0x8350 - 0x8000:0x8354 - 0x8000] == bytes.fromhex('7c429c47')
    put(m, 0x8350, bytes.fromhex('3c3c0000'))  # moveq #$42,d6 / sub.w d7,d6 -> move.w #0,d6
    assert L(m, 0xd0c0) == 0x42
    put(m, 0xd0c0, struct.pack('>I', H))  # sub.l #H,d2 (top line)
    assert m[0xd0e2 - 0x8000:0xd0f0 - 0x8000] == bytes.fromhex('b0bc000000426f027042720ee3a8')
    assert H % 2 == 0 and H // 2 < 128
    # cmp.w #H,d0 / ble.b +4 / moveq #H/2,d0 / add.w d0,d0 / swap d0 / lsr.l #2,d0 (= lsl.l #14: d0 < H)
    put(m, 0xd0e2, struct.pack('>HHHBBHHH', 0xb07c, H, 0x6f04, 0x70, H // 2, 0xd040, 0x4840, 0xe488))
    assert L(m, SKYFLAGS) == 0x9000  # TRANS, INDEX $40 (block 8)
    put(m, SKYFLAGS, struct.pack('>I', 0x8000 | SKYBLOCK * 8 << 6))
    skyfile = cart(sbunpack.pack(bytes([0x11]) * (640 * 160 // 2)))
    colours = []  # per slot: cart blob grass and bridge ground ramps + road and bridge textures (src/roadcol.s)
    zgr = []  # per course: ground table length and bridges (src/roadcol.s)
    surf = []  # per course: the location's special surface type (GB 01:641c) and its entries (road.s rules)
    roads, miss = [], []  # per course: on-road objects, missile entry types for 50_road.py
    depth = []  # per course: 0 or (tile rows P, entries, row base per offset j: road.s shade)
    hors = {}  # per slot: the horizon's cart blob and colours (shared by the sets)
    roads0 = {}  # per slot: road texture, GB road palettes kept, palette number per entry and set
    for run, (st, slot, b, k) in enumerate(runs):
        e = bytearray(m0[TABLE - 0x8000 + b * STRIDE:TABLE - 0x8000 + (b + 1) * STRIDE])
        ptr = lambda o: struct.unpack('>I', e[o:o + 4])[0]
        old = sbunpack.unpack(ORIG_ROM, ptr(32))[0]
        prof = course(k, desc, SETS[st])
        n = int(len(prof) * STEP)
        assert n <= 357 * 64, (k, n)
        curv = curvature(prof, n)
        no = len(old) // 4
        # GB road texture: colour indexes, rows 0..tp-1 by world entry (no Burnout start chequer),
        # one copy per GB road palette (roadcol recolours them at race start), then the planks
        if slot not in roads0:
            klens = [lens[runs.index((s2, slot, b, k))] for s2 in range(len(SETS))]
            lp = json.load(open(os.path.join(ROOT, 'build', 'gbroadpal', 'pal%d.json' % k))).get('lines')
            if lp:
                lpal = {int(y): tuple(map(tuple, c)) for y, c in lp.items()}
                br = lambda pal: sum(map(sum, pal)) / 9
                for y in sorted(lpal)[1:-1]:  # a line brighter / darker than both neighbours (New York's 109:
                    d0, d1 = br(lpal[y]) - br(lpal[y - 1]), br(lpal[y]) - br(lpal[y + 1])  # the dashes outvoted the
                    if d0 * d1 > 0 and min(abs(d0), abs(d1)) > 5:  # road: a light line across it) -> the one above
                        lpal[y] = lpal[y - 1]
                line = gbline(k)[2]
                dj = [lpal[min(143, max(min(lpal), round(line(j))))] for j in range(DEPTHJ)]
                pl = sorted(set(lpal.values()))
                gpals = pl, [[pl.index(c) for c in dj]]
            else:
                gpals = roadpal(k, klens)
            tp, trows, other = roadtex(k, pals=lpal if lp else gpals[0])
            bp, brows, bj0, bgnd = roadtex(k, os.path.join(ROOT, 'build', 'gbsurface', 'water%d.png' % k),
                                json.load(open(os.path.join(ROOT, 'build', 'gbsurface', 'water%d.json' % k)))['depth']) if k in BRIDGED else (0, [], 0, [])
            # bridge entry t (from its start) = the shot's offset t + the car's from the camera (the
            # shot has the car at the bridge's start): the planks start where the GB's do, no seam
            jc = round((PMAP[2] - 16) / 32)
            brow = lambda t, bp=bp, bj0=bj0, jc=jc: max(t + jc, bj0) % bp
            if k in PLANKS:
                brows, bgnd = [brows[j % bp] for j in PLANKS[k]], [bgnd[PLANKS[k][-1] % bp]] * len(PLANKS[k])  # the gap's (black chasm)
                bp = len(brows)
                brow = lambda t, bp=bp: t % bp
            kept, nums = palmerge(*gpals, (ROADROWS - bp) // tp)
            dtab = None
            if lp:  # rows out of road.s's reach (behind the camera) take the farthest palette
                dtab, nums = [i * tp for i in nums[0]], [[nums[0][-1]] * kl for kl in klens]
                # the ground's band colours faded per half entry offset jh (distance 16 jh + 8)
                fd, ramp = fade(k, lpal), json.load(open(os.path.join(ROOT, 'build', 'gbground', 'ramp%d.json' % k)))['ramp']
                fy = lambda jh: fd[min(143, max(min(fd), round(line(jh / 2 - 0.25))))]
                dgnd = [rgb16(tuple(round(t + (c - t) * fy(jh)) for c, t in zip(ramp[4 * q * len(ramp) // 256], FADE[k])))
                        for jh in range(2 * DEPTHJ) for q in range(64)]
            roads0[slot] = tp, trows, other, bp, brows, kept, nums, brow, bgnd, dtab, dgnd if lp else None
        tp, trows, other, bp, brows, kept, nums, brow, bgnd, dtab, dgnd = roads0[slot]
        depth.append([tp, n, dtab, 2 * (n + 256), dgnd] if dtab else 0)
        brs = bridges(k, SETS[st], n)
        rows = [struct.pack('>H', nums[st][i] * tp + i % tp) for i in range(n)]
        for e0, e1 in brs if k in BRIDGED else ():  # bridges: the planks' rows after the road's
            rows[e0:e1] = [struct.pack('>H', len(kept) * tp + brow(i - e0)) for i in range(e0, e1)]
        segs = segments(k, SETS[st])[0]
        surf.append((max(GBR[0x641c + 3 * sg[3] + t] for sg in segs for t in range(3)), brs))
        # the ground per half entry (roadcol builds it): its length, the bridges' half entries, then
        # the GB ground measured around the surfaces (shore())
        zgr.append(cart(struct.pack('>H', 2 * (n + 256)) + b''.join(struct.pack('>HH', 2 * a, 2 * b) for a, b in brs)
                        + bytes.fromhex('ffff') + shore(k, SETS[st], n, brs) + bytes.fromhex('ffff')))
        slope = hills(k, SETS[st], n)
        data = b''.join(rows[i] + struct.pack('bb', slope[i], curv[i]) for i in range(n))
        img, mpath = minimap(curv)
        ai = path(sbunpack.unpack(ORIG_ROM, ptr(48))[0], curv, no)
        new = {32: sbunpack.pack(data), 36: sbunpack.pack(img), 0x4e: mpath, 48: sbunpack.pack(ai)}
        # shortcut: 2P (parked) keeps Burnout's objects (+56), drawn with whatever is at their bitmaps
        o2 = objects(sbunpack.unpack(ORIG_ROM, ptr(56))[0], n, no)
        objs, combos = side[run]
        # look-ahead past the line, as Burnout's (shortcut: these copies stay shown when picked up)
        objs = sorted(objs + [(e + n, c, x, 0, 0) for e, c, x, kd, gx in objs if e < 600])
        widths = gfxs[run][2]
        # x even: its bit 0 = REFLECT (GPU $f03a8c; Burnout's left-side objects): an odd x drew the
        # bitmap mirrored, leftwards from XPOS (bridge posts GB x +-80 -> +-393: one width off)
        # the missile entry (road.s) first, blank at entry 0: parked there before the line, it only goes
        # a few entries forward once the line is passed (from the file's end, its ~700-entry move ran
        # before the GPU restart for ~30 frames: the horizon went down; user 2026-12-13)
        o1 = struct.pack('>HBBh', 0, t0 + ntypes - 1, 0, 0) + b''.join(
            struct.pack('>HBBh', e, t0 + combos.index(c), 0, (x - left(widths[combos.index(c)])) & ~1)
            for e, c, x, kd, gx in objs) + bytes.fromhex('ffff')
        miss.append([t0 + combos.index(c) for c in MISS])
        # contacts (50_road.py): entry, kind, GB x, half-width, byte offset in the objects file, type
        roads.append([(e, kd, gx, ROADK[kd], 6 * i + 6, t0 + combos.index(c)) for i, (e, c, x, kd, gx) in enumerate(objs) if kd in ROADK])
        assert objs_at + max(len(o1), len(o2)) <= GFX_END, 'GB objects do not fit'
        new[52], new[56] = sbunpack.pack(o1), sbunpack.pack(o2)
        g, blocks, _ = gfxs[run]
        new[24] = sbunpack.pack(g)
        pal = bytearray(ORIG_ROM[ptr(0x52) - 0x800000:ptr(0x52) - 0x800000 + 768])
        for i, c in blocks:
            pal[3 * i:3 * i + 3] = bytes(c)
        if slot not in hors:
            hor, hcols, top = horizon(k)
            rowc = [rgb16(hcols[HORCOLS.index(Counter(hor[1280 * y:1280 * y + 640]).most_common(1)[0][0])]) for y in range(H)]
            hors[slot] = cart(sbunpack.pack(hor)), hcols, top, rowc
        hcart, hcols, top, rowc = hors[slot]
        for i, c in zip(HORCOLS, hcols):
            pal[3 * i:3 * i + 3] = bytes(c)
        pal[3 * (16 * SKYBLOCK + 1):3 * (16 * SKYBLOCK + 2)] = bytes(top)
        new[0x52] = bytes(pal)
        # the sky's BG (+60) shows in the lines between the horizon's bottom and the road's first line:
        # the GPU ISR's SKYL sky lines end on the road, so entry SKYL - 1 is always just above it.
        # 1-3 lines on flat road: the last SKYG entries = the ground's main colour (the GB sky's top
        # colour made a dark line); up to 7+ at crests (the ISR starts lower): above those, the
        # panorama's bottom rows' main colours upwards (the GB's panorama comes down with the road)
        gk = ground(k)
        n60 = len(sbunpack.unpack(ORIG_ROM, ptr(60))[0]) // 2
        bg = [rowc[max(0, H - SKYL + SKYG + e)] for e in range(SKYL - SKYG)] + [max(set(gk), key=gk.count)] * (n60 - SKYL + SKYG)
        if k in FADE:  # night / fog: the GB panorama's bottom and the far ground are FADE[k]
            bg = [rgb16(FADE[k])] * n60
        new[60] = sbunpack.pack(struct.pack('>%dH' % n60, *bg))
        if st == 0:
            # under a level crossing: the shot's ground by half entry from its start (roadcol: W relative)
            wg = [bgnd[brow(w // 8)] for w in range(256)] if k in CROSS else ground(k, True)
            assert all(len(r) == 76 and max(r) < 4 for r in trows)  # roadcol's pair LUT
            # FADE: the ground past road.s shade's window (and before its first run) = FADE[k]
            colours.append(cart(struct.pack('>256H', *([rgb16(FADE[k])] * 256 if k in FADE else ground(k))) + struct.pack('>256H', *wg) + struct.pack('>H', len(kept))
                                + b''.join(struct.pack('>4H', *(rgb16(c) for c in pal), other) for pal in kept)
                                + struct.pack('>H', tp) + b''.join(bytes((r[j] * 4 + r[j + 1]) * 4 for j in range(0, 76, 2)) for r in trows)
                                + struct.pack('>H', bp) + b''.join(struct.pack('>76H', *r) for r in brows)))
        for o, d in new.items():
            e[o:o + 4] = struct.pack('>I', cart(d))
        e[40:44] = struct.pack('>I', hcart)
        e[44:48] = struct.pack('>I', skyfile)
        tabs[st] += e
        zts[st].append(cart(zones(m0, b, n, no)))
        print('20_tracks: %s slot %d = GB course %d, %d entries (Burnout track %d, %d), %d objects, %d types, gfx %d bytes, '
              'road texture %d rows' % (SETS[st], slot, k, n, b, no, len(objs), len(combos), len(g), tp))
    mw = [{gfxs[r][2][side[r][1].index(c)] for r in range(len(runs))} for c in MISS]
    assert all(len(w) == 1 for w in mw), mw
    json.dump({'objs': objs_at, 'blank': t0 + ntypes - 1, 'edge': EDGE, 'roads': roads, 'miss': miss, 'surf': surf, 'depth': depth, 'track': TRKNEW, 'groundram': GROUNDRAM,
               'mxoff': [left(w.pop()) for w in mw], 'car': PMAP[2]},
              open(os.path.join(ROOT, 'build', 'road.json'), 'w'))
    # race module per-track tables -> 9-entry copies in the cart
    pick(m, 0x8080, 0, TABLE, *(cart(t) for t in tabs))
    lea(m, 0x853c, 0x6e476, table(m0, 0x6e476, 4, ASSETS))  # init routines
    # per-frame routines: Burnout track 0's ($102b8) is a sunset script (after 1200 frames it fades
    # the scenery colours to night, lights the racers, a CLUT entry): slot 0 (GB Arkansas, a day
    # course) gets track 3's, an empty one (bra $1042c) as tracks 3-7's
    assert L(m0, 0x6e496) == 0x102b8 and L(m0, 0x6e496 + 12) == 0x102a4
    lea(m, 0x86d6, 0x6e496, table(m0, 0x6e496, 4, [3 if b == 0 else b for b in ASSETS]))
    pick(m, 0xe4dc, 1, 0xe5e6, *(cart(struct.pack('>9I', *z)) for z in zts))
    # opponents' speeds $c0b0: 3 difficulties x 8 tracks x 16 bytes -> 3 x 9 (stride $90)
    lea(m, 0xbe50, 0xc0b0, cart(b''.join(m0[0xc0b0 - 0x8000 + 0x80 * d + 16 * b:0xc0b0 - 0x8000 + 0x80 * d + 16 * b + 16]
                                       for d in range(3) for b in ASSETS)))
    assert m[0xbe5c - 0x8000:0xbe60 - 0x8000] == bytes.fromhex('cefc0080')
    put(m, 0xbe5c, bytes.fromhex('cefc0090'))  # mulu.w #$90,d7
    groundroad(m, colours, zgr)
    # Racers stay on the road, as on the GB (it never leaves the road, no slowdown at the edge):
    # src/gpuedge.s replaces the GPU 1P lateral clamp ($16800, speed loss beyond $10200 = grass).
    # 2P program untouched (parked).
    g = lambda a: 0x12100 + a - 0xf03000
    assert m[g(0xf03396) - 0x8000:g(0xf0339c) - 0x8000] == bytes.fromhex('980202000001')  # movei #$10200,r2
    # GB pace (user 2026-11-30): at the same speed shown, a GB step covers ~4x fewer entries than
    # Burnout moves (Burnout ~7 entries per frame at full speed, GB ~1.4-1.7 x STEP): every racer's
    # forward move (GPU 1P loop, `add r2,r0` at $f03210, all racers) is divided by 4: sharq #15,r2
    # -> #17 at $f03208. A race lasts ~3-4 min as on the GB; speeds, steering and drift unchanged.
    assert m[g(0xf03208) - 0x8000:g(0xf0320a) - 0x8000] == bytes.fromhex('6de2')  # sharq #15,r2
    put(m, g(0xf03208), struct.pack('>H', 27 << 10 | (15 + PACE) << 5 | 2))
    new, old, car = PMAP  # GB perspective (see GBC)
    t = list(struct.unpack('>%dH' % (3 * PERSPN + 3), m[PERSPTAB - 0x8000:PERSPTAB - 0x8000 + 6 * PERSPN + 6]))
    for i in range(PERSPN):
        t[3 * i] = new[i]
    put(m, PERSPTAB, struct.pack('>%dH' % len(t), *t))
    # The road ends at the cut (user 2026-12-01: past it, the steps repeating the cut's place drew a
    # straight strip towards the horizon, ignoring the bends; ground shows there, as on the GB). GPU
    # 1P line loop: r15 = $1a0 steps down to 0 (`movei` $f038de), screen line from 416 - r15
    # (`moveq #13,r21 / shlq #5` $f0391a): both -> NEND = n << 5 <= the cut's step (lines unchanged).
    # shortcut: NEND is a multiple of 32 (the road stops up to 31 steps, ~8 lines, before the cut).
    nend = (new.index(max(new)) >> 5) << 5
    assert m[g(0xf038de) - 0x8000:g(0xf038e4) - 0x8000] == bytes.fromhex('980f01a00000')  # movei #$1a0,r15
    assert m[g(0xf0391a) - 0x8000:g(0xf0391c) - 0x8000] == bytes.fromhex('8db5')  # moveq #13,r21
    put(m, g(0xf038e0), struct.pack('>H', nend))
    put(m, g(0xf0391a), struct.pack('>H', 35 << 10 | (nend >> 5) << 5 | 21))
    # (the panorama, anchored on the road's top line (68000 $d0aa), comes down onto the road's end:
    # as on the GB, whose road starts on the panorama's bottom line)
    # racers are drawn $12c position units ahead of their position (GPU `movei #$12c` at $f03534
    # and $f0363a; immediates word-swapped): the car's step's new distance (it keeps its line)
    for a in (0xf03534, 0xf0363a):
        assert m[g(a) + 2 - 0x8000:g(a) + 6 - 0x8000] == bytes.fromhex('012c0000'), hex(a)
        put(m, g(a) + 2, struct.pack('>H', car))
    # starting grid ($c230: 7 x (position offset, x), -1600 per place)
    grid = [struct.unpack('>ii', m[0xc230 - 0x8000 + 8 * i:0xc238 - 0x8000 + 8 * i]) for i in range(7)]
    assert [p for p, x in grid] == [-1600 * (i + 1) for i in range(7)]
    put(m, 0xc230, b''.join(struct.pack('>ii', p // GRIDDIV, x) for p, x in grid))
    edge = asm('gpuedge.s', TRK=TRKNEW, EDGE=CLAMP, K=CURVK)
    assert len(edge) == 64, len(edge)
    put(m, g(0xf03390), edge)
    ui9(mods)


def groundroad(m, colours, zgr):
    """Install the ground/road colours (see ROWS): roadcol replaces $fa2a, the GPU (1P) reads GROUND."""
    rc = cart(asm('roadcol.s', TAB=cart(struct.pack('>9I', *colours)), ZTAB=cart(struct.pack('>%dI' % len(zgr), *zgr)), GROUNDRAM=GROUNDRAM))
    assert m[0xfa2a - 0x8000:0xfa30 - 0x8000] == bytes.fromhex('3039000c1b22')  # move.w $c1b22.l,d0
    put(m, 0xfa2a, struct.pack('>HI', 0x4ef9, rc))  # jmp roadcol (it ends with rts)
    g = lambda a: 0x12100 + a - 0xf03000  # GPU 1P program in the module
    assert m[g(0xf038ce) - 0x8000:g(0xf038d6) - 0x8000] == bytes.fromhex('9814fd6c000aa694')
    put(m, g(0xf038ce), bytes.fromhex('9814') + struct.pack('>HH', GROUNDRAM & 0xffff, GROUNDRAM >> 16) + gpu('nop', 0, 0))
    # Per record (r9 = the line's absolute distance): r23 = loadw($100000 + (r9 >> 4) * 2): the
    # course's ground per half entry (roadcol; was ((r9 >> 2) & 255): one band period for the whole
    # course, no bridges) = move r9,r23 / shlq #12,r23 / shrq #15,r23 (bits 3-19: up to 128 KB,
    # negative distances (the grid) at its end) / bset #20,r23 / loadw (r23),r23; the r7 computation
    # in between is kept as it was. (alt r2 = GROUNDRAM is set but no longer used.)
    assert GROUNDRAM == 1 << 20
    new = (gpu('move', 9, 23), None, gpu('shlq', 32 - 12, 23), None, gpu('shrq', 15, 23), None,
           gpu('bset', 20, 23), None, gpu('loadw', 23, 23), None, gpu('nop', 0, 0))
    for a in GPUBG:
        o = g(a) - 0x8000
        old = m[o:o + 22]
        assert old[:2] == gpu('movefa', 1, 23) and old[20:22] == gpu('or', 22, 23), hex(a)
        put(m, g(a), b''.join(w if w else old[2 * i:2 * i + 2] for i, w in enumerate(new)))
        # its div r23,r22, unused now, was still running at the movefa r5,r22 that follows (TRM bug 13:
        # the late quotient overwrites it; the removed sub r22,r23 waited for it): off
        assert m[o - 8:o - 6] == bytes.fromhex('56f6'), hex(a)
        put(m, g(a) - 8, gpu('nop', 0, 0))


def ui9(mods):
    """The race and title modules: 9 choices (src/track9.s stubs) and 9-entry track tables."""
    s = cart(asm('track9.s'))
    jsr = lambda n, size: struct.pack('>HI', 0x4eb9, s + 4 * n) + bytes.fromhex('4e71') * ((size - 6) // 2)  # nop

    def site(mod, a, old, n):
        m = mods[mod]
        assert m[a - 0x8000:a - 0x8000 + len(old)] == old, (hex(mod), hex(a))
        put(m, a, jsr(n, len(old)))
    site(RACE, 0x8062, bytes.fromhex('e54841f82000d0c0'), 0)  # lsl.w #2,d0 / lea $2000.w,a0 / adda.w d0,a0
    site(MENU, 0xa368, bytes.fromhex('30382052d041c07c0007'), 1)
    # shortcut: the 9th entry of the menu tables (outline, name, pictures) is Burnout track X9's
    # until the menus are redone
    for a, stride, sites in ((0x1f1a0, 4, (0x9cc6, 0xa388)), (0x1f0f8, 8, (0x9e46,))):
        t = table(mods[MENU], a, stride, list(range(8)) + [X9])
        for x in sites:
            lea(mods[MENU], x, a, t)
