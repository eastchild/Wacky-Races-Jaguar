# Relay: Wacky Races on the Super Burnout engine

Handoff for the next session working on branch `feat/super_burnout_engine`. Read README.md
first (user-facing overview, build requirements); this file holds the working knowledge.

## Goal and user decisions (2026-11-26)

- Port *Wacky Races* (GBC) onto the engine of *Super Burnout* (Jaguar, 1995). The user chose:
  **full Wacky Races gameplay** (items, racers) on top of Burnout's engine; vehicle graphics =
  **GB sprites enlarged with sharp pixels** (no smoothing filter: the user rejected filters
  twice on `main`); music = **GB tunes converted to Burnout's sample-based player**.
- Work lives in this repo, this branch. **Commit only when the user asks** (2026-12-09: the user asks
  "fait les commits necessaires" after a verified change; one commit per feature). Keep README.md
  up to date (English + French sections).
- The old recompiler port is on `main`; its untracked artifacts were moved to
  `../Wacky-Races-Jaguar-recomp-artifacts/`.

## Status

Done and verified in JagMCP (not on a real console):
- `build.py` rebuilds the cart from the original Super Burnout ROM (identical game with no
  patch). Output `build/wacky.j64` + `../output/Wacky Races (Jaguar - Burnout engine).j64`.
- `patches/10_cars.py`: the 7 bikes are the cars of GB racers 0-6, x2, 4 bpp, own colours,
  straight (2 bounce frames) + 3 steering levels per side; start/finish and crash animations
  per racer (crash = car spins, rider hidden). Race logic identical to the original
  (HUD/positions compared through a crash).
- Racer choice (2026-11-27): Options > Select bike (title module `$994e08`, P1 choice `$204e.w`,
  0-6; boot default 4 = Ant Hill Mob). Player (racer struct 0) drives car `$204e`, the racer
  that had it gets car 0 (swap done by `carpal` at race start). The 7th bike was a cheat (flag
  `$20e0`, set by a pad code at `$8b58`): the test at `$af38` is now `bra.w`, so 7 choices.
  Each choice keeps the Burnout bike's stats (race reads `$6e4d6[bike]`, model `$18ff8[bike]`).
  Verified in JagMCP: 7 choices cycle; race with `$204e`=4: player = Ant Hill Mob, Slag's car
  is an opponent, start-line animation fine.

- Tracks (2026-11-27, `patches/20_tracks.py`, verified in JagMCP: all 9 slots load and race,
  lap wrap OK): 9 GB courses in 9 slots (user: add a 9th slot rather than drop a course; keep
  the GB curve strength even if the HUD map is a tangle). Slot k = GB course k on the scenery
  of Burnout track ASSETS[k] (road textures, routines, sounds, opponents' speeds; slots 1 and 2
  use day tracks 6 and 7, slot 8 = track 5). Full races (4 laps, results, back to the menus)
  run in Virtual Jaguar (2026-11-29, ARCADE challenge test). Not checked: the 2P objects file.
- Scenery (2026-11-27, `patches/20_tracks.py`): GB roadside objects (own types, colours,
  patterns from segment byte 2), GB panorama as the horizon (104 lines), plain GB sky colour,
  palette per track. Verified in JagMCP: slot 0 (Arkansas) to 825 frames, slot 5 (Michigan)
  start. Slots 1 (Hawaii) and 2 (Alaska) freeze at the start in JagMCP only: in Virtual
  Jaguar (2026-11-29, headless + Neuro, see Tools) both race fine to start+1300 frames while
  driving (B, steering), objects/HUD/horizon OK. All 9 slots then raced in Virtual Jaguar to
  start+1300 (keys "b:400,b+left:300,b:300,b+right:300", ~15.8 s on the timer, 79-108 mph):
  no freeze.
- Ground and road (2026-11-29, `20_tracks.py` groundroad()/roadtex() + `src/roadcol.s`, see
  "GROUND AND ROAD" below): GB ground bands per screen line, GB road textures (unprojected tile),
  no shoulders/kerbs/edge lines/start chequer, sky BG table = GB sky colour. Verified in Virtual Jaguar:
  all 9 slots at start+500, slots 0/3/4/7 driving to start+1300 (curves, skid marks) fine.
  (The first version only recoloured Burnout's grain: streaky; replaced by the GB textures.)
  Sky colour (2026-11-29): the main colour of the panorama's top row (pixel (0,0) was a
  cloud on slots 3/6: pale band at the top); verified in Virtual Jaguar, 9 slots.
- GB menus (items 2-4 below), ARCADE's 3 courses in a row, GB race HUD (item 6): done
  2026-11-29, verified in Virtual Jaguar. 8 racers (Red Max added) with the GB locks (4 racers
  locked, silhouettes, A refused): 2026-11-29, see "8 RACERS + LOCKS" in item 2-4.
  (The darker Arkansas sky and speckled road at start +1500 frames = Burnout track 0's sunset
  script: FIXED 2026-11-30, see item 7 "NIGHT FADE FIXED".) NOW = item 7 (gameplay), then 8 (music). Item 7 state (2026-11-30): ROAD
  OBJECTS DONE (see item 7 "ROAD OBJECTS ON THE JAGUAR"): drawn from the ROM streams, contacts
  and effects in src/road.s. ITEMS DONE 2026-11-30 (item 7 "ITEMS ON THE JAGUAR": roulette, BONUS
  icon, C fires, turbo / projectiles / shield / freeze). GB RULES DONE 2026-11-30 (item 7 "GB
  RULES ON THE JAGUAR": ARCADE's own 9 courses, one pass at the GB pace, CHECK POINTs, TIME 0 =
  lost, places 1-3 qualify). GB PODIUM DONE 2026-11-30 (item 7 "GB PODIUM ON THE JAGUAR",
  with the cups, the CRAZY lock and the racer unlocks). Also DONE 2026-11-30: objects at the
  GB places and size, player starts last, Arkansas night fade fixed, GB RACE START (no fly-in /
  voice / burn, GB 3 2 1), audit fixes (road.s find +6, fire read every frame, TIME-out text),
  objects centred (left-edge x) + GB ground bands animated, GB-EXACT PERSPECTIVE (item 7 "GB
  PERSPECTIVE DONE, second version"). 2026-12-01 (user played Arkansas ARCADE to the end; item 7
  "ROAD END FIX" and "USER FEEDBACK FIXES"): road ends at the GB cut (no straight strip in
  bends), Burnout's results / name entry gone (podium right after the line), FINISH banner
  drawn, BRIDGES (water / chasm + planks, Arkansas / Missouri / Oregon), projectile fixed
  (single sprite, from the car). Automated check after each build: test/arcade_check.py
  and `arcade_check.py champ` (CHAMPIONSHIP result + the 8 places' points) (~1 min each, both
  pass 2026-12-03, ROM 8f8297fad701). AUDIT FIXES 2026-12-03: the TIME TRIAL clock (road.s mdraw,
  TTF) stops while paused (`$c1ab0`, Burnout's pause flag; verified: TTF frozen with `$c1ab2` = 1);
  RAM addresses shared by hud.s / road.s / gbmenu.s live once in src/ram.inc (`.include`, rmac
  -i src); build.py remakes a GB asset when its tool is newer than its output (shortcut: not
  when a shared module like gbrace.py changes: delete the outputs). Waiting for
  the user's test of the projectile fix. ENDURANCE, CHAMPIONSHIP and TIME TRIAL rules done
  2026-12-03 (see their RULES entries); the ramp jump and the GB surfaces were done 2026-12-02
  (item 7 "SURFACE RULES DONE"); the 8th racer 2026-12-03 ("8TH RACER DONE"); the race music
  2026-12-04 (item 8 "RACE MUSIC DONE"), the menu music and the race jingles the same day ("MENU MUSIC
  DONE", "JINGLES DONE"). Next: the user's listening test (volume VSTEP). Latest (2026-12-04): race
  exit white / black BG, the horizon line, the DSP buzz, hill crests (item 7 "CHECKS + HORIZON LINE + BUZZ
  DONE", "HILL CRESTS: PANORAMA DOWN TO THE ROAD DONE"), ROM 12f538b897c5. Latest (2026-12-05):
  item 7 "USER TEST FIXES 2026-12-05" (road shake at rest, Burnout's sounds off, the GB start
  wipe, smoother sign select; BigPEmu purple screen reproduced, NOT fixed), ROM 0526e5dd1774;
  then "BIGPEMU: UNINITIALISED RAM" (likely cause found and cleared at go, not yet confirmed in
  BigPEmu), ROM 96ecd9dc38d3. Then "BURNOUT SPEECH OFF" (the "best time" at the line; the race tunes' wave channel off), then
  "GB ENGINE SOUND", then "GB RACE EFFECTS", then "GB BUMPS AND HITS", then "OPPONENTS' SHOTS", ROM 5cbaeabf6c72.
  Latest (2026-12-06, item 7, after "OPPONENTS' SHOTS"): the shots' images swapped (oil slick =
  slide, bomb = stop: "FIX 2026-12-06", user-confirmed in game), then "CARD -> START WIPE": the
  card waits for its jingle then fades out to white as the GB, the white before the start wipe cut
  from ~2.3 s to the GB's ~45 frames (Burnout's fade wait and race song load dropped, race module
  stored RAW, roadcol: grass by the blitter + road by a pair LUT, WIPES' first 11 frames
  dropped), "BLACK FRAMES FIXED" (hud.s olp) and "WIPE TOP LINES FIXED" (wipe staged, applied by
  olp), "RACE TUNE AFTER THE FLAG", "GB EXPLOSION AND WRECK", "GB ITEM ANIMATIONS (GHOST, W,
  LIGHTNING)", "CARD JINGLE MUTED AT ITS END", "W COLOURS FIXED", "GB OPPONENTS: THE CONVOY", "GB CONTACTS". ROM 8935faf362d5, arcade_check + champ pass.
  Latest (2026-12-12, item 7 "GB END OF RACE"): Burnout's end-of-race animation replaced by the
  GB's (1ST / 2ND / 3RD, not in TIME TRIAL; the car stops, the wipe, white, podium), places 1-8,
  TIME TRIAL and the ENDURANCE win verified; then "W VANISHES AT THE CAR" (road-object contacts
  8 GB steps earlier as the GB, find by MOFF), ROM 65a80cec60e4, arcade_check + champ pass.
  Then (2026-12-13) "BUG AUDIT 2026-12-13": ARCADE pause quit -> the title (was a stale podium),
  build.py --raw keeps output/, test/pause_quit.py; ROM 8ab3623d9181, arcade_check + pause_quit pass.
  Committed (branch feat/super_burnout_engine, not pushed): 2026-12-09 212b537 card jingle,
  16849fa W colours, 8bd803a convoy, f39c3e0 GB contacts; 2026-12-12 746f5f6 GB end of race,
  c1b9402 W contact timing; 2026-12-13 the bug audit fixes (+ this status line); working tree
  clean after it.
  Then (2026-12-13, committed) "BURNOUT HOLES FILLED": cart() and the patched modules fill
  the ~1.6 MB of Burnout's 2 MB the game no longer reads (2P kept working): 1779 KB free, ROM
  1c3f41c68af8, arcade_check + champ + pause_quit pass.
  Then (2026-12-13, committed) "GHX DRIVER ON THE 68000": the GB sound driver translated to
  the 68000 plays the tunes from the GB scores (the logged song / menu / jingle streams gone):
  2257 KB free, ROM 1de16f4cd8ef, ghxtest + arcade_check + champ + pause_quit pass.
  Then (2026-12-13, committed) "USER TEST FIXES 2026-12-13": pause freezes the opponents,
  TURBO plays its GB jingle 8, A fires / C brakes. ROM 4a462e2a0d9a, ghxtest + arcade_check +
  champ + pause_quit pass.
  Then (2026-12-13, committed) "HORIZON DROP": the missile entry first in the objects file
  (mdraw no longer moves it ~700 entries before the GPU restart at the line). ROM f5c3ed1e3a77,
  arcade_check + champ + pause_quit pass.
  Then (2026-12-13, committed) "HUD / PLAYER GONE, CARS DOUBLED": the GB hit sequence gets a
  guard step and the GPU template writers clear the LINK bits / mask w (a bad sprite triple no
  longer sticks until the race's end). ROM f9c0972dd196, arcade_check + champ + pause_quit pass.
  Then (2026-12-13, committed) item 7 "SURFACES PLACED AND FADED AS THE GB": the 641c thirds
  are last first (every surface was misplaced by up to 2 thirds), shore fades of the ground,
  river / lava / ice on the road tile + palettes, Oregon bridge tile fixed. ROM 3ffcb165f1c1,
  arcade_check + champ + pause_quit pass.
  User check 2026-12-14: rivers, crossings, ice, Arkansas OK; Missouri planks and Oregon's
  bridge width redone and validated by the user (item 7 "SURFACES PLACED AND FADED AS THE GB" >
  USER CHECK 2026-12-14, committed). All special surfaces are now user-validated.
  Then (2026-12-14, not committed) item 7 "NEW YORK / MICHIGAN ROAD SHADING": their road
  palettes by screen line, then (user: objects black, no Michigan fog, wrong New York night)
  objects' colours + the ground faded by distance (road.s shade), then (2026-12-16) objects faded
  by distance (GPU descriptor per scale, 2 bpp CLUT slots) + crest fill, then (2026-12-16 round 4)
  look-ahead rows + New York light line. Validated by the user, committed.
  Then (2026-12-16) item 7 "TIME TRIAL START AND ITEMS CHECKED": the user's (3); one
  fix (start wipe's grey frames, hud.s WFUL). Validated by the user 2026-12-17, committed.
  Then (2026-12-17) item 7 "OPTIONS PASSWORD": the user's (4) (the challenge select
  slide was already done: MUTTLEY pulls the signs, 2026-12-02). Validated by the user 2026-12-17, committed.
  Not checked yet: the sound (no audio dump), real hardware
  (blitter overlapping copy, load time vs the 11 dropped frames).
  Left for later by the user (2026-12-09, "3 4 et 5 on le fera plus tard"): (3) TIME TRIAL start
  and the items by a real pickup + fire (W / ghost, also against the rival: GB CONTACTS); (4) menu
  leftovers: challenge select slide animation, Options PASSWORD; (5) the portrait's second face
  (C52F hurt face: DONE 2026-12-19, "GB PORTRAIT FACES"), 2 players. The "white screen": the user no longer sees it (2026-12-20). Small GB gaps closed
  2026-12-20 (item 7 "SMALL GB GAPS CLOSED"). BigPEmu: dropped by
  the user ("oublie BigPEmu").
  Then (2026-12-23, user: a new emulator, jagemu: "essaye de faire tourner la rom dessus") the game
  runs in jagemu, zero or random RAM at power-on: see "JAGEMU" below. ROM f20c54a83ee7.
  Then the race's picture in JagMCP ("JagMCP" at the end of that part): ROM 968826277f30, and the PAL wipes: ROM 750ace9a618e, committed. Then Hawaii's road stripe (same part): ROM b4728125f854, committed.
  Then whole races on the 9 courses in jagemu (2026-12-24): races hung, New York / Michigan never started at 60 Hz. Fixed: ROM f666a107db2e, committed. See "WHOLE RACES" in the JAGEMU part.
  Then the picture shift at CHECK POINT banners and a freeze when a bolt appears (same part): ROM f6062b7c5ad8 (current), committed.
  Test in Virtual Jaguar AND jagemu from now on, JagMCP for any change to the race ISR (jagemu shows what VJ hides: time, bus, RAM).

## JAGEMU (2026-12-23): the game on an emulator with real timing

`D:\source_codes\jaguar-tools\bin`: jagemu.exe (window), jagrun.exe (headless, `--help`).
- `jagrun ROM --super --frames N --pad "F:KEYS,.." --shot-every N PREFIX --wav F.wav --audit
  --dirty-start SEED` (random RAM: ALWAYS test with it, 2 bugs hung or muted the race only then);
  `--advise N`, `--timeline N`; `--agent`: JSON session (run, continue, regs, mem, write, break,
  watch A LEN w, step, dis, profile start/stop, `profile 40 68k`, shot, pad). A field = 442780 ticks.
- To ARCADE Arkansas: `0:none,700:a,704:none` then a at 854, 1008, 1162, 1316, 1470, 1624, 1778 (each
  released 4 fields later), `1932:b`; ENDURANCE / CHAMPIONSHIP / TIME TRIAL: 1 / 2 / 3 x down from 930.
What was wrong (none visible in Virtual Jaguar):
- Menus stuck at the first unpack: our ISR never wrote INT2, so the 68000 kept the interrupt's bus
  priority and starved the GPU. The JagMCP hang at `$f030fe` was this too, not a JagMCP bug.
- Race over 1/60 s: the ISR ran into the display. Now ~13-14 ms: road / hud / late.s run from RAM
  (build.py ramcode, copied by 90_racers.py's entry stub: $170000), the sound after the ISR,
  interruptible (late.s end), one HUD value per frame (hud.s update), the HUD's static part drawn by
  the main program under the start wipe (cdstart -> sig: 11 ms), gbapu.s apuw as a jump table,
  Burnout's $9c9c rewritten (late.s curve). road.s stands still during the end wipe (TOUT): it
  used the whole frame, the main program never left the race after TIME OVER.
- late.s: a wait for the GPU with a video interrupt pending takes it off (else the GPU starves) and
  reruns the ISR at its end; gstop: see "JagMCP" below.
- OP: scaled object HEIGHT = rows - 1; REMAINDER >= 1.0 (0 for one line); every object of the list is
  walked at each line (gbmenu's title road: groups behind BRANCH objects); link 0 = the OP runs away.
- RAM is not zero at power-on: road.s / hud.s / late.s variables cleared at the race module's entry
  (90_racers.py); 60_music.py: the title's restore of the sample table $1ffc00 from $ac130 is
  skipped with its save ($9e3a), it copied old RAM: the race hung reading a sample size.
- Data labels in an `.org 0` source (`X: dc.w 0`) assemble to LOW addresses: variables go in ram.inc.
- Place graphic $d85e: it jumped to an odd address for place 8 (not "harmless reads"): rts.
Checked on this ROM: jagemu, start of a race 755/760 ISRs on time (the others < 1 ms, not visible),
1498/1500 in the race, no black frame; random RAM: 4 modes start, win -> podium -> next course,
TIME OVER -> RETRY -> race, quit -> title; sound level the same with zero / random RAM (not listened
to). VJ: arcade_check, champ, race2, pause_quit pass. Not checked: real hardware, 2 players. Left: `--audit` warns of 68000 writes to Jerry's RAM while
the DSP runs (single writes may be lost under load: not seen).

### JagMCP (2026-12-23, committed right after c676333): ROM 968826277f30
The user asked if the game starts in JagMCP: it had not been tested. Menus passed, but every race of
f20c54a83ee7 showed only the background (game and HUD counters running). JagMCP is PAL (50 Hz).
- Cause: our late.s gstop let the GPU end its OP interrupt when stopped inside it. Its OBF write
  ($f00026) just after the new OLP stops the object processor for good (no list write-back, no GPU
  interrupt). Swapping olp and gstop is NOT enough (black some frames later). Fix: G_CTRL = 0 at once.
- A late ISR (display on) froze it for good too. Fix: gstop writes OBF first, BEFORE G_CTRL = 0 (after:
  no effect). Checked with forced delays (0-12 ms, one frame in 16): each late frame is lost, the next is
  right, in JagMCP (OBF patched in a live session) and jagemu NTSC / PAL (patched ROM).
- Checked on 968826277f30: JagMCP ARCADE and TIME TRIAL, Arkansas, ~700 / ~650 frames from the start wipe;
  jagemu timing, random RAM, win / TIME OVER / quit, TIME TRIAL, PAL; VJ tests. Not checked in JagMCP: a
  whole race, 2 players.
- PAL wipes (2026-12-24, committed, ROM 750ace9a618e): the start / end wipes stopped at line ~240 of PAL's
  287 (road and car seen under them). 40_hud.py WH 147 -> 180 rows, the pattern (32-row period) goes on.
  Seen in jagemu PAL (start, win, TIME OVER) and JagMCP (start); NTSC and VJ checks pass. The menus still
  leave PAL's bottom lines black (not asked).
- Hawaii / Alaska (2026-12-24, ROM 750ace9a618e): the 2026-11-27 freeze at the start is GONE. JagMCP, ARCADE
  and TIME TRIAL, 4 runs, ~1200 frames from the start wipe (~800 driving, items, explosions): no freeze, no
  black frame in the shots (one per 50 frames). Not known which change since November cured it. Course forced
  by writing SLOT ($14601c, .w) on the course card, before B (JagMCP frame 1932, jagemu 1460).
- HAWAII STRIPE FIXED (2026-12-24, committed, ROM b4728125f854): a 1-line black / pale blue / white stripe
  across the road at fixed places (seen in JagMCP and jagemu). tools/gbroadpal.py also sampled a picture with no road at
  the end of each course (palette NOROAD); on Hawaii it was the only sample of one step (key "35,34,42"), so
  the road took it there. The tool skips it now; measured again: only that key changed (and New York's
  "0,0,42", unused: it goes by lines). Checked: jagemu, 9 courses in ARCADE, 900 fields each, a dark-line
  search finds only real scenery (Missouri's planks, Nevada's crossing, a ramp's shadow); JagMCP Hawaii
  ARCADE / TIME TRIAL, the shots that had it; VJ tests pass.
- THE 9 COURSES RUN IN JAGMCP (2026-12-24, ROM b4728125f854): the 6 others (slots 3-8) in ARCADE, same run as
  Hawaii / Alaska (~1200 frames from the start wipe, B held, no steering): no freeze, no black picture in the
  shots (one per 50 frames). Arkansas: ~700 to 1300 frames on 968826277f30.
- WHOLE RACES, 9 COURSES, JAGEMU NTSC (2026-12-24, committed, ROM f666a107db2e): one ARCADE race per course,
  autopilot, up to 13000 frames, the lateness of every race ISR. On b4728125f854 this found (none seen before):
  1. RACES HUNG (68000 at $b780, divs by 0, no exception vector set) on Hawaii, Alaska, Nevada, Mississippi
     (dumps) and Oregon (same stop, no dump). The opponents' path file (RAM $afd74) was over its 1000 bytes, the
     minimap's path ($b015c) overwrote its end: a racer aimed at a wild point. 20_tracks.py path(): a point per
     320 entries (was 200), PATHMAX assert; 90_racers.py $b772: the divisor is never 0.
  2. NEW YORK / MICHIGAN NEVER STARTED AT 60 HZ (PAL: New York did): road.s shade took 7.5 ms a frame, the ISR + the sound
     filled the frame, the main program never ran. (So the "9 courses, 900 fields" dark-line search above did
     not drive on these two.) late.s end: a second owed sound running is dropped. shade: the words are ready
     in the cart (50_road.py: P rows of JN, 64 rows of 2 JN), only copied: ~2.2 ms. tools/shadetest.py
     (Unicorn, ~40 s) checks it against its spec: 16169 positions (the old code passes too).
  3. The picture jumped ~5 frames at the finish line: hud.s place copied the 3 images (5 KB) in one frame. Now
     in race RAM (ramcode, 90_racers.py's entry copy). Same for the first lightning: copied by cdstart. CDV is gone.
  4. The wipe's bitmap from RAM (ramcode), not the cart (the OP starved the 68000: Mississippi's start).
  Now: no hang, no missing ISR; 6 races reach the line; Hawaii, Michigan and Oregon were still running at 13000 frames
  with this autopilot (it hits things; Michigan finished on the build before). ISRs > 1.2 ms late (visible at the top), per race of 10-13000: Arkansas 1, Hawaii 2,
  Alaska 58 (40 after the line; worst 6.3 ms), Missouri 1, New York 28 (2.9; 1330 with the first fix), Michigan 7 (2429),
  Oregon 0, Nevada 1, Mississippi 22 (21 in the start wipe, 4.4). Left: ~2 frames shifted at the line (3 ms:
  the banner at its largest + top3; top3 with fewer reads won only 0.3 ms, not kept).
  Also checked on this ROM: jagemu win NTSC / PAL, TIME OVER + RETRY, TIME TRIAL (random RAM), the lightning forced
  (5 places, no late frame); VJ arcade_check / champ / race2 / pause_quit; JagMCP New York, Mississippi (~1200
  frames), Arkansas' line -> podium -> Missouri's start. Not redone on it: quit in jagemu, PAL TIME OVER (both OK
  on the build before), the other courses in JagMCP. Not checked: 2 players, the console, whole races in PAL.
- WHOLE RACES, ENDURANCE AND CHAMPIONSHIP, JAGEMU NTSC (2026-12-24, same ROM f666a107db2e, measure only): 9 courses
  each, up to 13000 ISRs, SLOT written at frame 1300 (their course card comes earlier than ARCADE's): no hang, no
  missing ISR. ISRs > 1.2 ms late (worst, ms), slots 0-8:
  ENDURANCE 31 (7.7), 22 (4.6), 9 (3.9), 7 (6.2), 85 (5.6), 84 (12.1), 13 (4.9), 5 (3.0), 2 (3.1);
  CHAMPIONSHIP 0, 0, 0, 2 (4.3), 15 (3.9), 7 (2.0), 1 (2.9), 1 (1.5), 1 (1.6).
  ENDURANCE: an elimination was undone (EOUT / TOUT cleared) to drive the whole course: all 9 reached the line, 5
  of them last. CHAMPIONSHIP: 5 reached it, slots 0, 1, 2, 5 still running. The modes' own course chain: not run.
- PICTURE SHIFT AT CHECK POINT BANNERS, FIXED (2026-12-24, 90_racers.py, committed). A real ENDURANCE elimination stops
  the car right before the banner: ~158 frames (2.6 s) shifted down at Arkansas and at Michigan. The big banner keeps the
  object processor on the bus, the frame had no margin left, and a late ISR keeps the next one late. Burnout's per-frame
  work nobody sees or hears is off (rts): the CLUT flash $9dc6, the hidden HUD's speedometer $dad2 and map dots $ed80, the
  muted engine sounds $e092: ~3 ms less a frame (Arkansas 13.7 -> 10.7, New York 14.9 -> 11.8 at frame 2400).
- FREEZE WHEN A BOLT APPEARS / GOES, FIXED (same day, 40_hud.py / 90_racers.py; committed; an OLD bug, in f666a107db2e
  too). Found by the 21 races on the build with only the fix above (279bd696ef34): ENDURANCE Alaska frozen ~0.2 s, ARCADE
  Oregon no race ISR for 5+ fields. hud.s rewrites SRC while the GPU may be copying it: a new LINK was several 16-bit
  writes, the GPU could read half of it ($6ef50 STOP -> $161f00 CDOBJ read as $161f50, Alaska;
  back, $6ef00, Oregon): the OP followed garbage for ever
  and took the whole bus. Now STOP ($164700, ours, written by the entry stub), CDOBJ ($161f00) and WOBJ ($163f00) have the
  same address bits 3-10: a new link is ONE 16-bit write (asserted in 40_hud.py). A bolt forced every other frame, 1500
  frames of ENDURANCE Alaska: f666a107db2e 8 torn links and 24 stalls, now none.
- Checked on ROM f6062b7c5ad8 (both fixes), jagemu NTSC: 21 whole races (ARCADE 0-8, ENDURANCE 0-8, CHAMPIONSHIP 3-5),
  no freeze, no missing ISR, 5 ISRs > 1.2 ms late in all (worst 2.2 ms, single frames); the eliminations at Arkansas and
  Michigan: 0 late; win / TIME OVER (also PAL), quit, Michigan's finish line, TIME TRIAL; shadetest; VJ arcade_check / champ /
  race2 / pause_quit. JagMCP (pictures seen): New York ARCADE and TIME TRIAL
  Arkansas (~1000 race frames), Arkansas' line -> podium -> Missouri's start; no bolt nor CHECK POINT there. Not checked: 2 players, the console, whole races in PAL, the modes' own course chain.
- COURSE CHAINS AND WHOLE RACES IN PAL (2026-12-25, same ROM f6062b7c5ad8, jagemu --super --dirty-start 7, tests only):
  ENDURANCE and CHAMPIONSHIP from the 1st to the 9th course, NTSC and PAL: course order, set, counters $214a / $214c, racers
  left 8 -> 2 at the CHECK POINTs, a forced elimination -> RETRY -> the same course, points added over the 9 races, back to the
  title: all right, no hang; 3 ISRs > 1.2 ms late (worst 1.9 ms, NTSC CHAMPIONSHIP). The car was moved from CHECK POINT to
  CHECK POINT (NOT whole courses in a row); the player won all races but one (3rd).
  Whole races in PAL, autopilot: 9 courses x ARCADE / ENDURANCE / CHAMPIONSHIP, all reached the line: no hang, no missing ISR,
  no late ISR. (ENDURANCE eliminations undone before the line; 5 of the 9 were last at the line: RESULT $ff, as it should.)
  Not checked: 2 players, the console, sound by ear.
- ENDING AFTER ENDURANCE AND CHAMPIONSHIP (2026-12-25, user: "compare la scène avec la Game Boy puis ajoute-la"; committed,
  ROM ad92b0977e15). GB 0:057e, scenes $72 (ENDURANCE) and $3f (CHAMPIONSHIP) alike: C1A0 =
  $77 -> scene $78 = the CRAZY CUP's ending, credits, THE END (PyBoy: 1184 + 6590 frames identical to gbending's A.pkl);
  CHAMPIONSHIP only when the player leads the final standings (CB4A = C1C3), else the title. gbmenu.s: endur .done and
  champ (PPOS 1) -> ending. Standings ties: the HIGHER GB id is ahead (GB sort 02:74f5; the port had the lower): stand.
  Checked in jagemu (9th course by poking the counters): ENDURANCE NTSC to the title, PAL (Penelope, French) to the credits;
  CHAMPIONSHIP 1st -> ending, 2nd -> title, tied with id 0 -> ending, tied with id 3 -> title.
- Method: count GPU ISRs is not enough, LOOK at the picture some 50 frames later. A race is ~2030 frames
  from power-on (7-10 min); `cpu` breakpoints and `memory_write` in a live session save reboots; the
  course card waits for a button.

Next steps (user's list 2026-11-29, in this order):
0. (Resolved) the slots 1/2 freeze: gone in JagMCP too (2026-12-24, "JagMCP" in the JAGEMU part).
1. DONE 2026-11-29: left and right steering showed the same sprite. Burnout picks the pose-list
   half by sign(x - camera x) XOR sign(steering) and mirrors the frame (r1 -> sprite flag, set by
   the steering sign, by the side when upright): right turns showed the GB right pose mirrored.
   10_cars: GPU `$f034a8` xor r0,r2 -> or r2,r2 (half = steering sign, >= 0 = left = l poses),
   `$f0344e` addq #1,r1 -> nop and `$f03480` moveq #1,r1 -> #0 (never mirrored). Verified in
   Virtual Jaguar (short/long Left/Right, opponents too).
2-4. GB MENUS (user 2026-11-29: done together, NATIVE (not the recompiled GB code), all 4 modes,
   6 languages, animated like the GB). v1 DONE (patches/30_menu.py + src/gbmenu.s +
   tools/gbmenus.py), verified in Virtual Jaguar: GB title (cursor) -> CHOOSE YOUR RACER (7) ->
   SELECT A CHALLENGE (FUN/SUPER; CRAZY locked) -> course card -> race with that car and course.
   Title background (user 2026-11-29: "the road animated with Super Burnout's rendering", not the
   GB trick): 3 OP layers: GB title without sprites (sprites = logo + menu text; LCDC bit 1 off
   in PyBoy) with the ground bands per line (x=0 colour) under the road; the road = one 16 bpp
   SCBM per Jaguar line (75, TRANS, ROADTAB: hs/xpos from the GB road width, texture row = slot 0's
   roadtex tile by distance (BK/BD0 projection) + scroll SPEED per frame); the sprite overlay per
   cursor position (8 bpp, 0 = transparent) whose 2 animated colours (selected item, 32-frame
   cycle) are CLUT entries rewritten every VBlank. Verified in Virtual Jaguar (scrolls, cursor).
   Full screen (user 2026-11-29): 160x144 scaled x2.19 / x1.66 ($46/$35) = 350x238 from x 1,
   Jaguar line 12 (= the first visible line in Virtual Jaguar: YPOS 26). OP lists double-buffered
   (LIST, LIST1 = LIST+$1000): the ISR first shows the list built at the previous VBlank (and loads
   its screen's palette, LPAL0/1), then builds the other one: building 85 objects takes ~20 lines,
   the overlay written last was reset after the OP had started (logo shifted down + a fragment of
   its bottom at the top of the screen).
   Ground bands animated as on the GB (user 2026-11-29): GB title lines 94-143 of the background
   have their own CLUT entry each (GIDX..); the ISR writes the 50 colours of frame GFR of the GB's
   40-frame cycle (GTAB, from titleS_bK.png x=0, line 135's below) every VBlank on the title.
   Verified in Virtual Jaguar: bands move downwards with the GB colours.
   BOOT SEQUENCE (user 2026-11-29: GB static screens instead of Burnout's copyright, then the
   credits animation): module $994784 (copyright text + fades + loads the sound samples: kept)
   has empty texts ($9838/$9897) and no fade-in ($803c). gbmenu starts with the GB boot logos
   (Infogrames without "LICENSED BY Nintendo" (lines >= 114 blanked, as in the recompiled port),
   Warner Bros. Interactive; 317 frames each, colour-only changes (fades): index image + one
   palette per frame read by the ISR from the cart (CLIPS, tools/gbmenus.py boot_clips)), then the
   GB intro (gbmenus.py intro(): GB frames 712+8..712+914): sky = one colour per line (static
   screen), 2 credit signs = static BG map images moved by the scroll registers of the PREVIOUS
   frame, sprites = 8x16 tiles of the PREVIOUS frame's OAM (both verified pixel-exact in PyBoy);
   Jaguar: signs at $13c000 / right after it (SIGN1 by size: a fixed $13f600 was overlapped by a
   taller SIGN0 = the user's "duplicated rock with its hook below") / $130670, sprite tiles at
   $147000 (RAM, unpacked); per frame: sign object records in the cart (IREC: image, rows cut at
   the top (YPOS >= 0), rows shown, XPOS, YPOS), and the SPRITES COMPOSED by the 68000 into one
   160x144 8 bpp layer scaled as the screen (user: one scaled OP object per 8x16 sprite showed
   seams between the sections). The MAIN LOOP drives the intro (IFR): compose frame IFR into a free
   layer of 3 (OVB + n*$6000, $100000..; not SHOWN, not BUILT), then publish PSIGN (its sign
   records) + NEWBUF with interrupts off; the ISR builds the published frame and sets TAKEN. A
   first version (ISR-driven frames, 2 layers by frame parity) ghosted: compose took > 1 frame,
   so only one parity was ever composed and the other layer kept an old frame (user: "sprites
   doubled and blinking, one part fixed"). compose: clears only the box used before (rows and
   4-aligned columns, per layer at BROWS), skips transparent tile rows, unrolled 8 px when the
   tile is fully inside. Pace back to the GB's (language sign lands ~frame 1905 in VJ).
   A button skips to the language sign (see LANGUAGES).
   WARNING (2026-11-29): RELAY.md is not in git; a script once truncated it (open(p,'w') then a
   failed write) and it was rebuilt from the session transcript. Edit it with the Edit tool only.
   LANGUAGES (user 2026-11-29): after the intro (or a skip), the GB language sign (6 static screens
   = cursor positions, Up/Down wrap, A/B/C confirm; tools/gbmenus.py languages()) sets LANG (0-5:
   ENGLISH FRANCAIS DEUTSCH NEDERLANDS ESPANOL ITALIANO). On the GB only the racer select (header
   + scrolling description) and the challenge select header are translated (title menu, challenge
   and course names are not): screens per language, ids 1 + 10*LANG + (racer 0-6 / challenge 7-9).
   The sign's arrival is the intro's 3rd period (gbmenus.py PERIODS, GB frames 712+919..712+1055):
   the language sign is the BG (SCY decreasing: it slides down) and the GB window (sky, WY
   increasing from 0) hides the BG below WY: each frame's sign object is cut at the previous
   frame's WY (records carry the rows shown). Its image (152x144) is unpacked into FB0 (free
   during the intro). Verified in Virtual Jaguar: plane enters, sign slides down, then the static
   language screen.
   MODES (user 2026-11-29: the other title modes; Burnout rules until the gameplay step): MODE =
   title cursor. ARCADE: challenge (first course). ENDURANCE / CHAMPIONSHIP: their 9 courses (their
   RULES entries; before: one race on the first course, Burnout's own
   championship ($20ba 2) would go through its track select module). TIME TRIAL: racer -> course
   select (9 GB screens, slot order, record times, Left/Right) -> card -> race with $204c = 3
   (Burnout: `$6e4c0` = 0 opponents). OPTIONS: GB sign per language + objects (static list
   OBJREC, OBJON): the 4 cursor cars (selected/grey) and the DIFFICULTY (PRO KAMIKAZE BABY ->
   Burnout `$204a` 1 2 0) and SPEED (KMH MPH: shown only, no Burnout unit option) values; EXIT or
   Option -> title; PASSWORD: see item 7 "OPTIONS PASSWORD". Patches (TT header, values, cars) = opaque rectangles cut
   where captures differ (30_menu.py modes()), unpacked per language at PATCH ($13c000).
   All 9 course cards now (screens T_CARD+slot). GB facts: OPTIONS starts on EXIT, Down wraps.
   Menu state kept across races in RAM $2140 = $5742 (menus seen: back from a race -> title
   directly, no logos/intro/language), $2142 language, $2144 speed unit; difficulty read back from
   $204a. Verified in Virtual Jaguar: TIME TRIAL to an Alaska race alone, OPTIONS changes; NOT
   verified: the return after a full race.
   CART LAYOUT (2026-11-29, build.py): from $A00000 the patches' blobs (cart(), $A00000-$AF453E),
   then the patched modules PACKED with sbunpack.pack (race module 592 KB raw -> 181 KB; build
   checks each round trip): ~797 KB free. `--raw` stores them raw (JagMCP). Verified in Virtual
   Jaguar: menus, card, ~4 s black while the race module unpacks (as the original game), race OK.
   Now ~928 KB free (racer select below replaced its 60 static screens). Since 2026-12-06 the
   RACE module ($99e4b0) is always stored raw (its unpack was the white screen after the card,
   item 7 "CARD -> START WIPE"); the cart is 6 MB now and ~177 KB are left.
   RACER SELECT (user 2026-11-29: its animations; gbmenus.py racer_scene(), 30_menu.py racers(),
   gbmenu.s racer/rsframe/rstext): static screen T_RS+LANG (header + frame) + objects rebuilt each
   frame by the 68k into RAWB0/RAWB1 and published (RAWPUB, ISR rawobj): 3 scrolling bands
   (panorama GB y 49-120 at 1/2 px/frame, road 120-136 at 1 px/frame, both moving right; text
   136-143 = the description, scrolling left) + portrait + car animation (RSIMG: RSENT=10 frames
   per racer, RSSEQ). Band = strip + (col & ~7), XPOS sub-phrase via XTAB. Each description has its
   own period (1384..2568 GB frames, rs.json 'tper'); RSTXT entry (12 bytes) = packed strip
   (period + 168 wide, padded to 8), start (text enters at the right edge), period, width;
   unpacked per racer to RSTEXT. Left/Right = 66-frame transition as the GB (portraits slide,
   old car leaves, new car enters). RAM: strips $100000 (RSB), text $10a000 (up to 32 KB: the
   German Red Max text is 29.5 KB), images $112000: 2 slots of $f000 (30_menu.py RSSLOT).
   8 RACERS + LOCKS (user 2026-11-29: "add the missing vehicles, make the ones to unlock
   unavailable as on the GB"): 8 racers (Red Max = 7). GB lock mask `$CAD5` = $AA at start, bit
   per racer in a GB order (Dastardly bit 0, Red Max bit 2; table 05:408e); locked racers 1 3 5 7
   (Dastardly, Perfect, Army Surplus, Red Max) show a silhouette portrait + car and their own text:
   "You must win the CRAZY CUP with X to unlock this vehicle": Dastardly <- Slag, Perfect <-
   Penelope, Army Surplus <- Ruffcut, Red Max <- Ant Hill Mob (GB code 02:72f7-735a sets the bits).
   A on a locked racer does nothing (GB). Jaguar: `$2150.w` = unlocked racers (bit r = GB racer
   r; $55 written at the language screen = cold boot; `$2150`-`$2152` unreferenced by Burnout).
   Images/texts = 12 sets (tools/gbmenus.py racer_scene: 0-7 unlocked, 8+i = LOCKED[i] as captured
   with the GB's own mask); gbmenu.s rsidx maps racer -> set (LKI), rsload unpacks the set of a
   racer into slot r & 1 when it comes in (racer entry, transition start: neighbours are never in
   the same slot; all 12 sets = 212 KB did not fit). One CLUT: 263 colours merged to 255 (closest
   pairs, 1 GB step apart). gbmenus.py text capture skips languages whose 12 strips exist (delete
   build/gbmenu/rs_text* after changing it); MAXT 6600 (German Red Max period ~4050 frames).
   UNLOCK RULE NOT DONE: CRAZY is still locked (needs the gameplay step's win rules); to test a
   locked racer, build with UNLOCK0=0xff in 30_menu.py (temporary).
   Verified in Virtual Jaguar: idle animation, Right/Left transitions, the new text enters from
   the right.
   (GB title mechanism, not used: road engine 0:32AE per line SCY/SCX/pal0 from (FF98) table,
   background loop 40 frames, 1610 distinct rows.)
   ARCADE CHALLENGE (user 2026-11-29: its 3 courses in a row): native, not Burnout's championship.
   30_menu.py CHSLOTS = each challenge's 3 slots in GB order (FUN 0 3 8 = Arkansas Missouri
   Mississippi, SUPER 7 2 4 = Nevada Alaska New York, CRAZY 6 5 1 = Oregon Michigan Hawaii).
   RAM $2146 = courses of the challenge started (go: +1 in ARCADE; chal and the language screen
   clear it), $2148 = CHAL ($2146-$2149 unused by Burnout: only opcodes match). Back from a race
   (gbmenu entry, $2140 = $5742): $2146 1-2 -> RACER = $204e, the next course's card, race; 3 ->
   cleared, title. Shortcut: no qualification (every race counts, whatever the position) until
   the GB rules (gameplay step); a Burnout race = 4 laps (~3 min each). Verified in Virtual
   Jaguar (45000 frames, B held, RAM polled through the GDB stub): FUN = slots 0, 3, 8 with
   $2146 1, 2, 3, then the title (the held B started a new challenge: $2146 1, slot 0). This also
   verifies the return to the menus after a full race.
   Remaining, in order (2026-12-17: all done: the slide = MUTTLEY pulls the signs, PASSWORD, the
   CRAZY / racer unlock rules in GB PODIUM). Red Max DONE 2026-11-29 (see 8 RACERS + LOCKS).
   GB facts: flow = Infogrames logo, intro, language (6), title menu ARCADE / ENDURANCE /
   CHAMPIONSHIP / TIME TRIAL / OPTIONS (cursor wraps), CHOOSE YOUR RACER (Right = next; locked
   racers are silhouettes, `$CAD5` = $FF unlocks all = MUTTLEY cheat), SELECT A CHALLENGE (slides):
   FUN = Arkansas, Missouri, Mississippi; SUPER = Nevada, Alaska, New York; CRAZY = Oregon,
   Michigan, Hawaii (locked at first, not by `$CAD5`), course card (name, picture, km), race.
   Jaguar: the title module initialises (VBlank ISR `$90ba`, music), its menu loop `$846e` = jmp
   gbmenu; gbmenu installs its ISR (OP list at `$14b600`: one SCBM 160x144 8 bpp x2/x1.5 + STOP,
   palette -> CLUT at VBlank, buffers `$130670`/`$136270` = title graphics area, screens unpacked
   by trap #1), pad: `$f14000` col `$81fe` long bits 24-27 = Up Down Left Right, bit 1 = A; B, C,
   Option = bit 1 with `$81fd`/`$81fb`/`$81f7` (active low). Exit: `$204e` car, `$2052` slot,
   `$204c` mode, `$1f13a` = 0 (title fade: its screen stays black), ISR restored, jmp `$a3a4`
   (title start-race path: music load `$9e3a`, return). `$830e` bne `$8608` (resume inside the
   Burnout menus after a race) -> nop.
5. DONE with the menus (2026-11-29): GB intro replayed from PyBoy captures (see the intro
   paragraph above), no code port.
6. GB HUD DONE (user 2026-11-29: the GB HUD instead of Burnout's; tools/gbhud.py, patches/40_hud.py,
   src/hud.s). GB: the HUD is all OBJ sprites (8x16) over the sky, and the game changes the OBJ
   palettes between lines (palette 6: white ring above row 31, green labels / red digits below;
   palette 5: the portrait's base brown), so gbhud.py stores every tile as colours resolved at its
   own rows (read on the screen; PyBoy's FF6A/FF6B do not read back). Tiles: BONUS label bank1
   d4-d8 (69,-6), value bank0 00 02 (71,12) (an item icon later), portrait bank1 6 tiles
   (14..30, -1/15), LAP ring bank1 c4-d2 (120,0) = RACE progress (40 frames over the whole race,
   tiles rewritten by the game), POS bank0 38+4(n-1) / 3a+4(n-1) "n" "/n" or bank1 LAST f6 f8 /
   FIRST fa fc at (4,31), TIME bank0 58+4d / 5a+4d at (33,31) (41,31), speed bank1 da+2d at
   112/120/128 y 32 + Km/h ee f0 / Mph f2 f4 at (140,32). GB RAM: TIME C52A (BCD), POS C52B.
   GB TIME rule (0:3e74, 1:527a): arcade start = race record (bank $31, 19 bytes in) [C1C6]
   (C1C6 = difficulty 0 BABY 1 PRO 2 KAMIKAZE = Burnout $204a as our menu maps it), other modes
   99; -1 per second; +65 (BCD, max 99) per lap. Start values by course (40_hud.py TSTART):
   Arkansas 99/89/87, Hawaii 99/95/95, Alaska 89/79/77, Missouri 94/84/82, New York 99/89/87,
   Michigan 92/82/80, Oregon 99/89/87, Nevada 90/80/78, Mississippi 94/84/82 (records matched to
   courses by their pointer word +4, via the gbtracks scene trick; Arkansas PRO 89 seen in play).
   Burnout: the 1P GPU program ends each list with its HUD bitmap object (GPU `$f03e74`: copies 16
   bytes from ($6d3fc), templates `$aeec0`/`$aeee0`, data `$bb070`/`$be870` 384x64 4 bpp holding
   laps, times, POSITION, the map and the rev counter); patched to copy SRC ($15ffe0, 24 bytes:
   SCBM 160x48 8 bpp at the menus' scale, LINK = STOP `$164700` since 2026-12-24, Burnout's `$6ef50` before; the list slot is 32-byte aligned,
   seen at $43a0). The 68000 HUD update `$c268` (every frame) starts with jmp hud: SRC (the OP
   rewrites scaled objects), CLUT 241-255 (8 shared colours + 2-4 per portrait), bitmap at
   $160000 (free race RAM up to the song $168ca6; signature + values at $161e00): static part when
   racer/unit changes, then POS ($6e4c2 1-7: FIRST, n/7, LAST), TIME (race clock `$f1bb68` in
   1/100 s, 0 until the start; laps = racer 0 +$66, -1 before the line), speed (racer 0 +$0c, x45
   /1024 km/h, x28/1024 mph: Burnout's full speed ~3370 -> 148 km/h as the GB), ring ((lap +
   +$24 / `$20c4`) * 40 / `$2058` laps). Burnout keeps drawing its HUD into its unshown buffers.
   ($d5da / `$d634` = a 68000 list builder for another mode, not 1P.) Menu: $2144 (unit) now
   written at the language screen too (was only by OPTIONS).
   Ring colours: tiles take each value's colour from the nearest sampled row ON THE SAME SIDE of
   row 31 (else the dot at the ring's bottom took the green of the labels below).
   Verified in Virtual Jaguar (arc.json: ARCADE FUN, B held; frames 2200, 3400, 4700, 9000,
   14000): PRO start 89, -20 in 20 s, +65 after a lap, POS 4/7, 112-150 km/h, ring dot moving
   with the race, HUD bright on night tracks (CLUT rewritten every frame), next course of the
   challenge restarts TIME and the ring.
   Shortcuts: TIME 0 does not end the race, BONUS stays 00, laps = Burnout's 4 (GB 3), 2P HUD
   untouched (the portrait's faces: done 2026-12-19, "GB PORTRAIT FACES"). Not checked: the other racers'
   portraits and the mph unit on screen; a list full of objects (the SCBM needs its 32-byte
   aligned slot, only seen aligned).
7. GB gameplay: bonus pyramids, per-racer items/gadgets, race events (jumps, holes, logs,
   bridge), GB rules (TIME countdown, championship). Biggest step; balance (no edge slowdown).
   GB facts seen while doing the HUD (PyBoy, Arkansas, racer 0, A held): 3 laps (~11200 frames);
   TIME 0 = race lost (probably the 1:425a C52A == 0 path, not read yet); a pyramid pickup turns
   the BONUS value into the held item's icon (the item icons sit in bank0 right after tiles
   00/02, seen in a VRAM dump); finishing 4th
   -> "Finished number 4 / Try again? A:Retry / B:Quit" (ARCADE needs a qualifying place: rule
   to read in the GB code, ~1:5299 C52B tests); the portrait switches to a second face at times
   (OAM tiles ac.. instead of b8..). Hooks ready: hud.s reads TLEFT ($161e0c) / POS, BONUS is a
   static tile pair in SLIST (make it a value like TIME).
   USER DECISIONS (2026-11-29): 8 racers per race (add an 8th racer to the Burnout engine, as the
   GB's n/8; the 7-racer Ruffcut/Red Max swap is temporary); order: ROAD objects first (W bonuses,
   pyramids, holes, bridge, CHECK POINT), then ITEMS (roulette, B effects), then GB RULES.
   GAMEPLAY RESEARCH (2026-11-29, PyBoy + disassembly, analysis/gbdis.py with GBDIS_RAW=1):
   - A GB race has 8 cars (C52B = position 1-8, HUD "n/8"); GameSpot: B fires weapons (Mario
     Kart style), password saves, no 2P.
   - Pad: FF94 = held (A 1, B 2, Select 4, Start 8, Right $10, Left $20, Up $40, Down $80),
     FF95 = new presses.
   - Item held = C529 low nibble (0 = none). B (01:5446, new press; blocked while C52D, C1FF,
     C526 or C534 are set) jumps through 01:545d (3 bytes per item): 0 none, 1 54ab, 2/3 54d1,
     4 548e, 5/6 5558, 7 5539, 8/9 5593, 10 5574, 11 5506, 12 54eb, 13 552c, 14/15 none. Using
     an item clears C529 and C1F1 and starts a sound (call 00c3 with b = sound). Effects NOT read
     yet (54ab sets C1D0-C1D2 = ff ff 00 and CADF; 548e = 40 ff 00 + sound $0b).
   - Pickup = green "W" icons on the road (object kind 1). Road objects near the car: list at
     FF9F (6-byte entries; 01:50dd tests x in [$70,$78) for 5 entries), kind = high nibble of
     entry+5, handlers 01:5137 (3 bytes each): 1 5168 (W bonus), 2 51c5 (tests racer C1C3 = 5),
     3 5207, 4 522d, 5 5275, 6 52c4, 7 52fe, 8 5346 (7/8 seen on the log bridge), 9 538e,
     0 and 10-15 none. W handler: collision test 53e8 (a=$78 b=$30), ignored while C526/C534/
     C1FF; the W disappears (counter in C8xx); if no item (C1F1 = 0): C1C4 = 2 -> item 4 at once
     (+1 BCD in CB22), else ROULETTE: C1F1 = 1, C1F2 = (C1E6 + FF9E) & 15; 01:53fc steps it
     (16 frames per step, 8 steps seen) then C529 = table 01:55af[C1C3 * 16 + C1F2]. Tables
     (internal racer id C1C3, not the select order): racers 1-5 and 7: 01 0a 04 05 0b 07 02 0c
     04 08 0b 07 0d 0a 0c 04; racer 0: 01 08 02 05 0b 05 02 0c 02 08 0b 05 0d 08 0c 02; racer
     6 = the common table with 02 for 04. The BONUS box shows the item icon (a ghost seen).
   - On-road object list per course: C506 -> ROM list (walked by 01:58e1; uses C52B < 3 and
     the difficulty C1C6). Also seen: pyramids of balls (explode on contact, car stopped ~2 s),
     holes, log bridge over water, CHECK POINT banner (time bonus?), dirt stretches.
   - Item ids seen from the roulette: 1 2 4 5 7 8 10 11 12 13. Unlock: 02:72f7.
   - (The C506 list is NOT objects: opponents' pacing (C50A, C52B < 3, difficulty C1C6).)
   - OBJECT STREAMS FOUND (= the "byte 2 reader" looked for in "Scenery background notes"): at
     each new segment 0:2c06 takes segment byte 2 = v (segment entries 4 bytes, pointer C1D9)
     -> stream pointer FFD1/FFD2 = word 31:4078[v]. 0:10ca (bank $31) spawns entries while
     C1D6 (step in the segment, 0-$77) >= entry step: entry 6 bytes = [step, palette number
     (matched/allocated in C801..C809: the 0:1115 palette slots), image (2 bytes, frame ref),
     x (signed: $70/$90 roadside, $00 / $30 / $d0 on the road), KIND << 4 | low nibble];
     step >= $78 ends the stream. Spawned into 8 HRAM slots FF9F + 6k ([distance (0-$77, +C1DB
     speed per frame; $78 = free), C8xx counter, the 4 bytes]); 0:101d advances them. Contact:
     01:50dd (x window $70-$78 = reaching the car) -> kind handler (see above).
     KINDS per pattern value (from the streams): 1 = W bonus (palette $30, image $5722, x 0;
     many patterns, e.g. 13-15 1f-21 2b-2d 37-39 75), 2 (14 15 20 21 2c 2d 38 39 44 45 50 51),
     9 (17 18 47 48), 4 (36), 3 (52), 5 (6c 71 73), 6 (6d 72 74), 7+8 (6e 6f 70: the log
     bridge), 12 (7e, no handler). SEEN (PyBoy, pattern forced on all segments, car centred,
     timer frozen; scratchpad kind.py): 1 = green W (roulette in the BONUS box), 3 = a vehicle
     parked on the road (explosion, car stopped), 4 = bushes (slows down to 0), 5 = CHECK POINT
     banner, 6 = FINISH banner (car stops: arrival), 7/8 = the red posts at the log bridge's
     edges, 9 = striped ramp (jump?); 2 = with W in the same patterns, effect not seen;
     12 (pattern 7e) = handler 5167 = ret: no contact effect (decor/marker). Forcing 7e hangs
     the PyBoy run (> 50 min, no frame done): do not force it.
   - HANDLERS READ (2026-11-30, 01:5137 table; all but 5/6 return while C1FF (exploding) or
     C534 (jumping) is set, then test the window 01:53e8: hit iff 0 <= $90 - a - x - C1E6 < b,
     i.e. |x + C1E6| < b/2 (car at C1E6 = -x; C1E6 = the car's lateral, +-88 at the road edges,
     Right = +)): 1 W (a $78 b $30): object removed, roulette (above); 2 PYRAMID (same window):
     the GB racer id C1C3 = 5 takes it as a W, everyone else EXPLODES (0:0e75: C1FF = 1, speed
     C1E1-C1E4 = 0, sound $0c; ignored while C1F3/C1F4 = item protections); 3 PARKED VEHICLE
     ($6c/$48): explosion; 4 BUSHES ($74/$38), 7 / 8 BRIDGE POSTS ($7c/$28): C526 = 1 / $81 / 1
     (bounce, direction), C527 $f6, C528 $62, speed 0, sound 7; 5 CHECK POINT (no window: on
     passing): TIME +65 BCD (max 99), in mode C1C4 = 3 a position check; 6 FINISH: race end
     (C52D); 9 RAMP ($74/$38): if speed C1D3 >= $40: jump (C534 = ff, profile 01:6534 / 6546,
     $6598 for C1C3 = 2). GB racer id C1C3 = (1 - car) & 7 (car = select order / `$214e`: from
     the gb_race_N states), so id 5 = the Ant Hill Mob.
   - On the 9 courses (ROM streams of the segments' byte 2): kinds 0 (roadside, x = +-$70 only),
     1 W (13-20 per course), 2 pyramids (26-40, pairs at x = +-$30 around a W at 0), 3 one
     vehicle (Oregon), 4 bushes (Nevada, 11), 6 one FINISH (course end), 7/8 posts (Arkansas,
     Missouri, Oregon; x = -+$50), 9 ramps (Hawaii, Mississippi; x = +-$18). NO kind 5 anywhere.
   - Image word of a stream entry = bank $31 table: bank byte, then 16 frame pointers by
     distance (index = 31:4000[distance] = 1 + 2 * (distance / 7.5)); the largest = +31.
   ROAD OBJECTS ON THE JAGUAR (2026-11-30, 20_tracks.py roadside()/stream()/image(),
   patches/50_road.py, src/road.s). Verified in Virtual Jaguar on Arkansas (slot 0):
   - Drawing: on-road objects (kinds in ROADK: 1 2 3 4 7 8 9) come from the ROM streams (exact
     frames; gbobjects.py's measurement gave them OTHER objects' frames), x = -GBx * LAT / 48.
     (Superseded the same day: all objects from the streams, FINISH drawn; see "GB RULES ON THE
     JAGUAR" and "OBJECT POSITIONS" below.)
   - OBJECT POSITIONS FIX (2026-11-30, user: objects misplaced vs the GB): measured in PyBoy
     (HRAM slots FF9F + 6k: spawn when the distance leaves $78, pass when it reaches $78 again,
     segment = (C1D7 - $CC00) / 4): an entry of segment s at step p spawns at the horizon and
     passes the car at segment s + 1, step p (the distance 0-$78 = one segment). The port placed
     it at segment s (one segment = ~102 entries early). Now e = (120 (s + 1) + p) x STEP, and the
     course ends at the FINISH's passing (segments()). Verified in Virtual Jaguar (Arkansas
     ARCADE, car centred, stopped at the GB positions): bridge posts on both sides at the GB's
     post passing (13, 40), the W in front of the car at (10, 55), the small pink post (54d0) on
     the right at (5, 101). Remaining difference (FIXED since: item 7 "GB PERSPECTIVE DONE,
     second version"): PERSPECTIVE. The GB shows one segment (~102
     entries) from the car to its horizon, Burnout ~400 entries: an object looks near and big
     much earlier, and roadside ones (1.27 x the road half-width) leave the screen's side when
     at the car (the GB grows them in the last steps). Fixing it = Burnout's projection (GPU
     line records, roadtex BK/BD0 fit, objects' and racers' scales) or a 4x longer track (does
     not fit: minimap 22848 entries, 16-bit object positions, track file RAM).
   - OBJECTS CENTRED + GROUND BANDS (2026-11-30, user: banners off-centre, animate the roadside
     colours as the GB). (1) The GPU draws an object's LEFT edge at its x (`$f03a18-$f03a38`: XPOS =
     $b4 + road + x * scale, no width term): every GB object sat half its width to the right (the
     160 px CHECK POINT / FINISH banners by half a road). 20_tracks.py writes x - width * SC / 32
     (screen px per bitmap px = r19 * SC / 2^20, per x unit r19 / 2^16); the missile entry too
     (road.s MXOFF, road.json mxoff). Verified: CHECK POINT centred over the road, posts at its edges.
     (2) GB ground (grass beside the road): each line's colour follows a pattern fixed in the world
     (it stops with the car), period 40 steps (10240 fine units on 7 courses). tools/gbground.py
     (ARCADE scene of each location, A through the card / countdown then held, car centred; line
     120, majority of 6 side columns, road-centre colours skipped) -> build/gbground/rampK.json = 40
     colours (majority per step % 40; purity only 0.3-0.7: the GB hills shift the rows). 20_tracks.py
     ground(k) = 256 words over 1024 units (GB: 1088); GROUND moved to `$100000` (= 1 << 20; Burnout's
     emptied pre-scale buffer); the two GPU record writers: r23 = loadw($100000 + ((r9 >> 2) & 255)
     * 2) (move r9 / shlq #22 / shrq #23 / bset #20 / loadw; r9 = the line's absolute distance).
     (SUPERSEDED 2026-12-01 by the BRIDGES: GROUND = the whole course per half entry, r23 =
     loadw($100000 + ((r9 << 12) >> 15)), built by roadcol; see USER FEEDBACK FIXES.)
     Verified: the bands move with the car. test/vj_ram.py got `notime` (TIME kept at 99).
     PERSPECTIVE FINDING (now applied: see GB PERSPECTIVE DONE below): at 25 entries before the CHECK POINT the banner is ~21%
     of the screen wide on the Jaguar, ~44% on the GB. Road width per line: the GB depth is
     ~642 units x (1 / rho - 1) (rho = road width / near road width), Burnout's original ~535 x the
     same, i.e. nearly the same perspective; but the GB road ENDS at ~102 entries (rho ~0.17, the
     panorama right above it) where Burnout's goes on to 416 entries (rho 0.04). PERSP = 4 put the
     horizon at the GB's depth by compressing everything: mid-distance objects are ~2x too small.
     The GB-exact fix: table distances x ~1.2 instead of / 4 (and the racers' $12c, the bend, the
     grid, roadtex, the missile back accordingly), the drawn road cut at ~102 entries and the
     panorama's bottom moved down to that line.
   - GB RACE START (2026-11-30, user: no pre-race animation, no "ready, set, go" voice, the GB's
     3 2 1, no burn at the start; 40_hud.py race_start(), hud.s cdstart / count, tools/gbcount.py).
     Burnout's start (68k main `$865a`): waits until the player's +$5e = 0 (the camera fly-in:
     +$5e = 2 from `$c012`, camera +$40 = +$24 - $3200 from `$bfe4`, caught up by `$92bc`), then
     sound $e "ready", 60 frames, $12 "set", 60 frames, $2 "go" (`$e038`), then `$c1b1e` = 0 = the
     start. Now: +$5e = 0 and +$40 = +$24 at init (also the 2P copies `$c056` / `$c028`);
     `$8668-$868e` = jsr cdstart / bra.s `$868e`: cdstart clears CDF and waits ($8ae6 frames) until
     hud.s has shown CDGO (186) countdown frames. GB countdown (measured in PyBoy, ARCADE course 1
     restarted, nothing held): "3" frames 747-808 (grows 30 frames), "2" 809-870, "1" 871-932, start
     933, flag sweep 949-960; tools/gbcount.py stores the 55 distinct images (difference with the
     frame before the "3", GB area 56,32 104x68) and the per-frame sequence. hud.s: while CDF < NCD
     the HUD object's LINK = CDOBJ (`$161f00`, a 104x68 8 bpp SCBM over CDB `$162000` at the GB
     place, HUD scale; rewritten every frame), the frame's image blitted into CDB when it changes.
     Colours: black / white = HUD shared, grey / brown = CLUT 254-255 through item 0's ICOLS (the
     "00" icon has no own colour; no item is held at the start). gbmenu `go` sets CDF = $7fff.
     The start-line pose (`$a67e`: a player at speed 0 before the start gets +$5a = 1 and sequence
     `$1a648`, which kept the car still ~2 s after the start) is skipped (bra.w `$a712`); the start
     burnout `$b356` (skid marks, smoke when accelerating below speed $640) is no longer called
     (`$a3e8`; it also ran later at low speeds, e.g. after a crash). Verified in Virtual Jaguar: no
     fly-in, 3 / 2 / 1 / flag, B held through the countdown -> speed rises from the start frame.
     hud.s time also shows the start value while `$c1b1e` != 0 (the clock runs in the countdown).
   - GB PERSPECTIVE DONE, second version (2026-11-30, user: "Lance la correction proposée";
     20_tracks.py persp(), GBC / GBD). Replaces PERSP = 4 below (objects ~2x too small mid-way).
     GB law, from the CHECK POINT banner's 16 frames (widths 32..160 GB px, frame k used at
     k * 7.5 steps): road / object width rho = C / (C + D), D = GB steps ahead of the car, C = 30
     steps; the road ends at D = GBD = 120 steps (rho ~0.2), where objects spawn. Units: 1 GB step
     = 0.85 entries = 27.2 position units. persp() keeps each of the 420 lines' scales and
     rewrites its distance so that scale / car's scale = C / (C + D): new = C * sc_car * (1 / sc -
     1 / sc0) units, capped at car + GBD steps (the cut: 3419 units, line step 362 on; the lines
     past it repeat the cut's place, and on screen the road already meets the panorama there, so
     the panorama was NOT moved). Racers' draw offset `$12c` -> 155 (the car's line keeps its
     screen place). Bend back to the original (no shlq patch). roadtex() maps each texture row
     through dold() (new -> original distance by interpolation; 27 rows). Grid gaps still / 4
     (GRIDDIV). MEASUREMENT NOTE: a first check compared the "CHECK POINT" sign alone with the GB's
     full banner and suggested a x2 error; on the full banner with its posts the Jaguar matches
     (~87 vs 88 GB px at 30 steps, ~112 vs 102 at 17 steps). Verified in Virtual Jaguar: banner
     centred and GB-sized near the car, road meeting the panorama, test/arcade_check.py passes.
     ROAD END FIX (2026-12-01, user: a fixed part of road far away, worst in bends): the steps past
     the cut kept drawing lines at the cut's distance; the lateral offset stays the cut's, its
     scale shrinks, so a straight strip ran from the bend to the vanishing point. GPU 1P line loop
     (r15 = steps left, screen line = 416 - r15): `movei #$1a0,r15` `$f038de` and `moveq #13,r21 /
     shlq #5` `$f0391a` -> NEND = 352 (multiple of 32 <= the cut's step 362; lines unchanged).
     The panorama (anchored on the road's top line, `$c1ad8` -> `$c1aa4`, 68000 `$d0aa`) comes
     down onto the road's end, as on the GB (road top = panorama bottom, GB line 94; road ~39% of
     the screen height vs GB 35%, was 47%). Lowering `$6e4d2` to keep the panorama up was tried:
     the freed lines show the sky BG table (`$b2e56`), not ground. Verified in Virtual Jaguar.
   - USER FEEDBACK FIXES (2026-12-01, after a full Arkansas ARCADE race), verified in Virtual Jaguar,
     arcade_check passes:
     - Burnout's results / name entry after the race: build.py patches the boot loop (cart code,
       not a module): `$9943be` `tst.w $20b0 / beq.w $994324` -> `bra.w $9943d6` (the pause-quit
       path: title module = gbmenu's podium). The podium now follows the line directly.
     - PROJECTILE doubled / blinking / not leaving the car (user, twice). Three causes, all in
       road.s's missile entry (the objects file entry moved in sorted order by swaps):
       1. The VBlank ISR starts the GPU (`$8b3c`) then runs road ($c268) while the GPU walks the
          objects file; the flag waited for at `$8ba8` ($c1b3c) is set at GPU `$f03778`, BEFORE
          the walk. Swaps under the walk showed the entry twice or not at all. Now road only sets
          MDRAW; `mdraw` (code + 4) moves the entry at the next ISR's start, before the GPU
          restart (`$8b1e` `move.l #$4080,$f02100` -> jsr mdraw / nop / nop, mdraw ends with it).
       2. The first move came from the file's end (~700 entries): too long at the ISR start (a
          frame lost its road). Now the entry follows the car while idle (blank), at most 24 swaps
          a frame (blank and sorted while catching up after the line).
       3. Placement: drawn at MPOS + CAR + MLEAD (4 entries past the car: at the car's own depth
          AND x the GPU sprite sort went wrong, the frame even changed run to run), x = -MX / 128
          - MXOFF + MCAR (119: a racer shows 50 px right of an object at its lateral, 0.42 px per
          object unit at the car's line, measured with test builds showing the parked entry; the
          screen x is linear: road centre + x / 2 * scale, GPU `$f03a18`). No curve term needed.
       Verified frame by frame (deterministic runs: item forced with `--cheat 00161E27:05
       --cheat 00161E29:80`; NOTE parallel Virtual Jaguar runs are NOT deterministic, run
       sequentially to compare): one sprite every frame, from the car (hidden behind the car's
       sprite for a few frames when centred), homing then flying along the bend.
     - FINISH banner missing: roadside() dropped it (e = n, the course end, filtered by e < n): kind
       6 now at n - 1. The CHECK POINT banners were drawn (checked stopped before the first).
     - FINISH banner seen at the START (2026-12-02, user: not on the GB): at n - 1 it stood right
       ahead of the grid. Kind 6 now in ROADK (half-width 0 = no contact) and road.s `finish`
       blanks it while LAP < 0, gives its type back after the line. Verified: no banner in the
       countdown (Arkansas ARCADE), arcade_check passes; the banner at the end not re-screenshotted.
     - BRIDGE POSTS off the bridge (2026-12-02, user: Arkansas rivers, Missouri crossings). Depth
       was right (GB: the posts pass the car at data step + 120 as the planks; posts 1484-1514 in
       the bridge 1480-1520, both sides staggered 10 steps on the GB too). Cause: bit 0 of an
       objects-file x = REFLECT (GPU `$f03a8c` copies it to the sprite's flags; Burnout's file: odd x
       = left-side objects, 669 of 674). GB x +-80 -> +-393 (odd): the posts were drawn mirrored,
       leftwards from XPOS = one bitmap width left (right posts on the planks at u +0.72 of the road
       half-width, left ones at -1.12; GB +-1.07). Also hit: the Oregon parked vehicle (x 32 -> 157).
       Fix: 20_tracks.py x & ~1 (posts now -1.04 / +0.9 to +1.04, measured in Virtual Jaguar,
       Arkansas ARCADE entries 1330-1369); road.s missile x even too, minus one more width (2
       MXOFF) since MCAR was measured on the mirrored bitmap. arcade_check passes. Missouri not
       looked at on the Jaguar (same kinds 7/8, same frame). Shortcut kept: GB objects are never
       mirrored (does the GB flip left-side sprites? not checked).
   - USER LIST 2026-12-02 (after comparing with the GBC; all verified in Virtual Jaguar):
     1. OPTIONS words: the cursor cars' 8-px aligned patch boxes were cut from the ENGLISH captures
        and drawn over every language (French "MOT DE PASSE" -> "1OT"). 30_menu.py modes(): the
        cursor patches per language (14 images per language: header, 3+2 values, 8 cars).
     2. MUTTLEY (French "Diabolo") pulls the signs: tools/gbmenus.py signs() / tt_signs() ->
        build/gbmenu/sign_*.png + signs.json; 30_menu.py signsel(); gbmenu.s signsel (chal, ttsel).
        GB facts: Right on the challenge / TIME TRIAL course select: the whole BG scrolls right 2 px
        a frame (SCX; how far depends on when Right falls), then the old sign goes on 4 px a frame
        and the new one comes in from the left at 4 px a frame, pulled by Muttley's rope (sprites).
        Left does nothing on the challenge select. Challenges show their courses' pictures in turn
        (the TIME TRIAL pictures, in the same box (32,32)-(128,88) of the sign rows): FUN
        Mississippi 128 / Arkansas 64 / Missouri 128 frames, SUPER Alaska 128 / New York 128 /
        Nevada 64; CRAZY locked: one image. The GB shows crowded sprite lines on alternate frames:
        take even frames (an "union" of two frames was off by one). Jaguar: background without
        the sign per language (header, ground strip), the sign = an object (SIGNA/SIGNB 160x128,
        rows 8-135), the transition = STRANS (94 frames: old x, new x, Muttley crop) with the crops
        (Muttley + rope only: the pixels the rest images explain are dropped) unpacked each frame
        into 3 buffers (the lists are double-buffered: a crop is shown 2 frames after it is
        unpacked; 2 buffers garbled it). CRAZY unlocked = its sign with the TT pictures (guessed
        128 frames each: not seen on the GB). TT Left = the previous course at once.
        Course cards (all modes) fade in from white (GB: ~60 frames): gbmenu.s showw.
     3. Shot left of the car: the CARS were drawn ~50 px right of their place (racer x + r6 =
        the sprite's left edge; Burnout's r6 = +-22 by mirroring, never mirrored since 10_cars:
        +22). 10_cars.py: lean table $6dc70 x = -60 (half the 96 px bitmap), upright +-22 at
        $f0347c/$f03484 nopped. road.s missile x = -MX/128 - MXOFF (MCAR gone). The confinement
        (gpuedge.s) CLAMP 180 << 8 (car's outer side at the road edge); EDGE ($d800) kept as the
        contacts' / objects' lateral scale.
     4. Wheels turn: cars are 2 bpp now (3 colours; WP = 3 phrases = 96 px for every frame, so the
        x offset is exact), racer descriptors 0-31 depth 1 (word +10; rider descriptors k+8 are
        used by the sequence path $f03678). Two pose lists per car (A: c0a l4 r4, B: c0b l4b r4b;
        gbcar.py saves l4b/r4b = the full lock's other frame), group 0 = A, 1 = B (carpal); gpupose.s
        picks the group by bit 8 of the racer's position (~4.5 frames at full speed, as the GB's
        4-5). The start sequence (seconds long) alternates c0a / c0b by step. 23.8 KB free in AREA.
     5. Hills: GB segment byte 1 = hill phase (1-4 + $82 up, 5-8 + $86 down, 10-15 both, $88 flat);
        the GB scrolls its road region (SCY $2a flat, up to +-18 lines). tools/gbhills.py measures
        the offset O by phase and step; 20_tracks.py hills(): Burnout slope (track byte 2) at GB
        step x = HILLK (1.0) * O(x - HILLLEAD 50), sum brought to 0 on flat entries. The GPU
        projects heights with no camera pitch, so this gives real 3D hills, not the GB's scroll.
     6. Road colours: the GB recolours its road per line by the line's place (world-fixed: a
        stopped car sees no change): 40-step ramps + sections (Arkansas dirt by byte 3 16->15->14).
        tools/gbroadpal.py (ARCADE runs, car centred, line 138): palette by (prev byte 3, byte 3,
        step) else q % 40. 20_tracks.py roadpal()/palmerge(): per entry the palette (entry e =
        step e / STEP - 120), merged to (ROADROWS $3c8 - planks) / tile rows palettes;
        roadtex(pals=) gives the tile as colour indexes (3 = other: New York's dashes); roadcol.s
        expands NPAL x P rows at race start. Track files compress less (cart 6 MB, see below).
     7. New York "night": the panoramas lost GB lines 73-93 (the band down to the road: New York's
        lit buildings and trees, the others' hills / grass / Mississippi's village). gbscenery.py:
        lines 0-93 on a flat stretch (FF42 = $2a) of the ARCADE race; New York 256 px (it wraps).
        H 104 -> 150 (94 rows x1.6), HORCOLS + block 12 (Mississippi has 52 colours). The sky moved
        to $120000 (zero in races, no race code references it): after the taller horizon it
        overlapped the HUD bitmap $160000.
     - Also found: TIME TRIAL races were stuck before the start (Burnout mode 3's VBlank ISR $8f60
       ran Burnout's TT HUD $ccd4, not $c268: no road.s / hud.s, the GB countdown never ended).
       50_road.py: $8fda bsr $c268, $8f6e mdraw hook.
     - CART 6 MB (build.py CART_SIZE $600000, the whole ROM1 space): the hills and road palettes
       made the packed track files ~450 KB bigger (30 KB were left in 4 MB). Virtual Jaguar runs
       it; a real cartridge / flash cart must support 6 MB.
   - ROAD SEAMS + NEVADA CROSSINGS (2026-12-02, user: "on voit les jonctions de routes sur les
     ponts et les portions dont la couleur a été modifiée"; level crossings = Nevada, not Missouri):
     - Road palettes: gbroadpal measures only ~1 GB step in 2 (car speed); the missing steps fell
       back to the global q % 40 ramp, which on Arkansas is grey with DIRT at 9 / 37: lone yellow
       lines on grey road and striped (alternating) transitions. roadpal() now gives an unmeasured
       entry the nearest measured entry's palette (ramp only if a course has none).
     - Bridges: the plank tile was indexed by the absolute entry (i % bp), so every bridge began
       mid-tile. Now entry t of a bridge = the GB shot's offset t + car (jc = (PMAP[2] - 16) / 32
       entries from the camera), clamped to the shot's nearest line: row max(t + jc, j0) % bp.
       roadcol.s indexes the W ramp from the bridge's start too (d0 = origin).
     - Nevada (location 7): its type 2 (byte 3 = 33, middle third) is a LEVEL CROSSING (the
       earlier "Michigan grey band" note was this). SURF = (0, 3, 6, 7); CROSS = (7,): W = the
       shot's x 0 colour (rails across the whole width, roadtex(src) now returns j0 and that
       column) by half entry from the start. Verified in Virtual Jaguar: Arkansas (no yellow
       lines, gradual dirt, planks start at the posts), Nevada SUPER course 1 (rails band full
       width as the GB shot); arcade_check passes. Missouri / Oregon bridges not re-screenshotted.
       Recipe for Nevada: as vj_script but Right + 250 frames before the 5th A (SUPER).
     - ALL SPECIAL SURFACES DRAWN (2026-12-02, user: check every course; Mississippi's river
       looked split in two). Types per location (01:641c): 2 Arkansas Missouri Oregon Nevada, 4
       Hawaii (lava flows), 3 Alaska (ice), 1 Mississippi (a river over the whole screen, no
       road: jumped with the ramps); New York / Michigan none. gbsurface.py takes any non-zero
       type (one per location; args = locations), SURF = all 7, bridges() = any non-zero type.
       Verified in Virtual Jaguar (TIME TRIAL, recipe: 3 x Down at the title, n x Right at the
       sign select): Mississippi river full width, Alaska ice; Hawaii lava not caught on screen.
     - GB SURFACE EFFECTS (01:63b1, every frame at the car, skipped while jumping C534): type 1
       C1E0 = 2 (speed capped at $80: crawl through the river), 2 C532 = 1 (speed capped at
       $140, not for C1C3 = 1), 3 C1E0 = 4 (ice: other accel / steering table), 4 explosion
       (0e75) unless protected (C1F3 / C1F4) and C533 = 0. Ramp (01:538e, kind 9, no shield
       test): speed >= $40 -> C534, profile 01:6534 (hop, speed < $140) / 6546 (jump) / 6598
       (GB racer id 2); profile byte = the car sprite's y per frame ($80 ends); in the air the pad
       is forced (A held, steering as at take-off; id 2 steers) and every contact skipped. GB
       physics table 01:4731[id] (words): +0 max speed (464-520), +12 accel 2/1/1 (by C1E0
       0/2/4), +24 steer 17/16/15, +36 lateral friction 6/4/1. Decels: 01:4689 = -8, 468f = -2.
     - SURFACE RULES DONE (2026-12-02, user chose ALL GB rules; road.s surf / ramp / vdesc,
       50_road.py, 20_tracks.py road.json 'surf' = per course (type, spans)). Player only
       (shortcut: opponents ignore surfaces). Speeds x SPK 6.9 (Burnout full 3370 = GB ~488):
       river cap 883 / -55 per frame, bridge cap 2208 / -13 (not GB id 1 = car 0 Slag), half
       acceleration on river / ice, lateral "grip": the lateral move per frame follows Burnout's
       by 4/6 (river) or 1/6 (ice, steering x7/8) per frame; lava = Burnout crash $d4b6 once per
       flow (LAVAF, cleared off the flow); bridge shake 1 px every other 8 frames. Jump: JUMPH =
       -byte x 2 px. SPRITE HEIGHT: the GPU 1P racer loop wrote descriptor +0 (height above the
       road, ~1 px per unit at the player's depth, read at $f03bfc) from the word at racer +$34,
       which the 68000 resets to $6db00 during the frame (writes to +$34 never showed): $f03570
       storew nopped, road.s vdesc writes +0 for the 7 racers (descriptor list = movei at
       $f03408, racer k = entry k) = word at +$34 (Burnout's crash hops kept) + JUMPH for the
       player. Verified (Virtual Jaguar, TIME TRIAL, GDB log of $6ba0c and VARS+40 by
       a throwaway script like vj_ram.py, car held centred / at the side by writing +$28): Mississippi ramp 909 -> jump to 48 px over the river 952-986, river without
       the jump 4165 -> 3077; Hawaii centred jumps the lava 1258-1326, off the ramp explodes
       once; Alaska ice halves the acceleration (716-748). arcade_check passes. Not checked:
       the bridge cap (test racer is car 0, exempt as on the GB), ice sliding on screen, the
       crash hops of the opponents after the vdesc move, the 2P program (parked).
     - ARCADE JUMP FIX (2026-12-03, user: "no jump at all" in ARCADE Mississippi): the jump ran
       (JT, JUMPH 48) but the car did not rise. GPU $f0345c: a racer whose word +$68 is not 0
       (always in ARCADE, a counter) takes Burnout's sequence path $f0362e, drawn with
       descriptor k+8 (list[k+8], +0 = 0, never written by the GPU) instead of k. vdesc now
       also writes JUMPH to list[k+8] +0 for the player. Verified on a throwaway build
       (CHSLOTS FUN = Mississippi first): car ~48 px up over the river, arcade_check passes.
       Hawaii ARCADE (same trick, slot 1 first, car centred): ramps 909 / 1521 jump the lava
       918-1020 / 1598-1632 (landing 1043 / 1665), no explosion, car seen in the air.
     - MISSOURI BRIDGE (2026-12-03): the GB draws the planks at near-fixed screen spacing, not
       in perspective: 20_tracks.py PLANKS {3: (24, 16)} = bridge rows plank / gap alternating
       per entry (period 2), CROSS (3, 7) = ground under the bridge from the GB shot column x=0
       (Missouri black chasm, Nevada rails), W ramp under the bridge = that ground colour.
       Verified on screen: many grey planks, black gaps, chasm unbroken both sides.
       VJ tip: two runs with the same GDB port hang the shell (vj_ram / gdb ports must differ).
     - SURFACES PLACED AND FADED AS THE GB (2026-12-13, user: "pas sûr du rendu des rivières
       (Mississippi) ni de la lave (Hawaii)"). GB truth (PyBoy, ARCADE, P = seg * 120 + C1D6):
       - Table 01:641c's 3 bytes per segment value are the thirds LAST FIRST: Hawaii seg 14
         (0x26 = 0,0,4) explodes at P 1803 (C1FF) and shows its lava at the bottom line from P
         ~1801, i.e. data step 1683 = its FIRST third; Alaska 0x1c (3,0,0) sets C1E0 = 4 (ice)
         from step 83, 0x1a (0,0,3) ends it at step 42; Oregon 0x2e / Arkansas 0x12 (2,2,0) set
         C532 (bridge; C1C3 forced 0 to lift the car-0 exemption) from step ~42 to the segment's
         end. Fixed in 20_tracks.py bridges() and tools/gbsurface.py surface() (2 - third): the
         symmetric values (river 0xc, 0x5, 0x11, 0x14, 0x1b, 0x28...) did not move; the others
         moved 40 steps (Hawaii's first TT lava 1258 -> 1224, now right behind its ramp;
         Arkansas TT bridge 2 1428 -> 1462, now exactly between its posts 1465-1524). road.s
         rules follow (road.json 'surf').
       - The GB fades the GROUND as the road palettes over the shores (Mississippi: grass ->
         blue over ~40 steps before and after the river, e.g. P 1041 lines 104-124 (168,184,104)
         ... (48,152,224)); the Jaguar's ground switched at once from the grass ramp to W, so the
         road (roadpal's fade) looked blue where the ground was still grass. tools/gbroadpal.py now
         also measures 'ground' (line GLINE 134, columns 0-2 / 157-159, data step P - GDELAY 116;
         calibration: line 128 = P - 114, line 138 = P - 118) keyed as the road palettes;
         20_tracks.py shore() -> ZTAB runs (first half entry, count, RGB) after the bridges'
         list, written by roadcol over GROUND: segments with a surface + the first third after
         one, outside the spans (W there) and only non-grass colours (~95 KB for 36 courses; all
         colours per half entry would be 525 KB).
       - River / lava / ice (BRIDGED = locations 0 3 6 7 are the only type 2): the GB keeps its
         road rows and recolours them, so only the bridges get the shot tile (roadtex src); the
         others show the road tile in roadpal's palettes (lava bands, water) like the GB.
       Verified in Virtual Jaguar (TIME TRIAL, Mississippi Right x8 frames ~4065-4140, Hawaii
       Right x1 ~3790-3910) next to PyBoy frames at the same places; arcade_check passes.
       Then (user: "vérifie aussi la glace d'Alaska et les ponts"): each location's TIME TRIAL
       surface vs a GB ARCADE one of the same length, the Jaguar car held by GDB (test/vj_ram.py
       stop=E centre) just before / on it, PyBoy at the same relative step. Arkansas bridge 2,
       Missouri planks, Nevada rails, Alaska ice: as the GB (Alaska's road is bluish before this
       TT ice: GB palettes of that segment pair, the ARCADE shot's context differs). OREGON was
       wrong (never screenshotted before; its shot was at the wrong third until the fix above):
       - the shot's bridge depth reached the far bank (lines <= 103): full-width rows of it
         repeated along the bridge -> roadtex(src) ends the tile where the water at x 0 does
         (not CROSS);
       - (WRONG, replaced 2026-12-14 below) Oregon's planks stretched to 62% of the road.
       ROM 3ffcb165f1c1, arcade_check + champ + pause_quit pass.
       USER CHECK 2026-12-14: rivers, Nevada crossings, Alaska ice, Arkansas bridge OK. Fixed:
       - Oregon ("la route au niveau du pont n'est pas très large"): gbsurface shot the LONGEST
         bridge (step 4200), which sits on a hill: narrower than the flat road edges roadtex
         uses (the 40% / 90% above). PyBoy frame by frame on the first bridge (640-720): the
         bridge = the road's full width on every line. tools/gbsurface.py SHOT {6: 640} (+ depth()
         of that bridge, 77; shot only at q >= 0: an empty on() range was vacuously true), the
         62% stretch removed from roadtex. Other shots unchanged (0 3 7 byte-identical).
       - Missouri ("reprend plutôt le même rendu que sur GBC"): the earlier "near fixed screen
         spacing" was wrong: PyBoy frames show the planks pass the car every ~8.4 GB steps (5
         per 40-step bridge), thick (near one: light top 2 lines, grey body 12, shade 4, then a
         ~6-line gap with posts). PLANKS {3: (22, 9, 11, 13, 15, 16, 19)} = 7 entries per plank
         (near -> far: shade, body x3, light edge, 2 gap rows with posts), ground = the gap's
         black. Limit: the GB bridge is not in the road's perspective, so the near plank is
         ~2x thinner than the GB's (keeping the GB's world period). Scratch: gbseq.py (PyBoy
         frames while a location's first bridge is in view).
       ROM 1936d3be8cb2, arcade_check passes; VJ TIME TRIAL Missouri e 338 / Oregon e 547.
   - NEW YORK / MICHIGAN ROAD SHADING (2026-12-14, user: "le rendu des courses New York et
     Michigan n'est pas bon, reproduis le rendu GBC"). Seen: Michigan's road one flat pale yellow,
     New York's dark with black bars. Cause: these two GB courses shade the road by SCREEN LINE (a
     depth gradient: Michigan light sand far / dark brown near, New York black far / grey near),
     not by the course; gbroadpal measured line 138 only, so screenK.png's other lines matched no
     palette and the tile was all index 3 (Michigan) / mostly 3 (New York).
     - tools/gbroadpal.py: 'lines' (LINES = 4, 5) = per GB line 96-143 the commonest exact set of
       3 colours between the flat road's edges (first 3000 frames; hills / bends outvoted).
     - 20_tracks.py: gbline(k) (roadtex's GB line <-> entry offset j mapping, split out);
       roadtex(pals={line: palette}) indexes each GB line against its own palette (nearest colour:
       best-overlap matching shifted indexes, light bars on New York); DEPTHJ = 112 offsets ->
       palette of the GB line drawing j; road.json 'depth' (P, entries, row base per j) + 'track'.
     - road.s shade (now only copies ready rows: "WHOLE RACES" in the JAGEMU part): rewrites the row words of the 112 entries
       from the camera (= the player's entry, DIST >> 5; lap wraps) = e % P + base[j].
       Shortcut: the GB's small per-course variation of these courses' palettes (line 138's 29 New
       York palettes) is dropped.
     Verified in VJ (TIME TRIAL New York / Michigan ~frame 3400 next to PyBoy frames): New York grey
     road, light kerbs, white centre dashes, dark far; Michigan's sand gradient. ROM 654c40799317,
     arcade_check + champ + pause_quit pass. Not checked: ARCADE / ENDURANCE / CHAMPIONSHIP courses
     of these locations on screen (same tables per course).
     Then (same day, user: "les objets sur les côtés de la route ainsi que les panneaux sont noirs,
     le brouillard est absent de Michigan, la nuit de New York ne correspond pas"):
     - Objects black: with FF97 set (New York $ff, Michigan 1) the GB OBJ palette setter 2E:6F84
       reads table 2E:7337, not 71E1; palette = stream palette (high nibble) + a level 0-15 by
       distance (15 = near, full colour; 0 = black New York / white Michigan; read from the OAM
       shadow C000: y 60-76 -> 0-3 ... y 108+ -> 15). gbobjects.palette(n, table); opal(pal >=
       $100) = table 7337; roadside() takes level 15 (0x10f | pal) on FADE courses.
       (Objects' fade by distance: done 2026-12-16, below.)
     - Ground fade: fade(k, lpal) = per GB line the share of colour left (road palette's distance
       to FADE[k] (black / white) over line 143's); dgnd = 2 * DEPTHJ half entry offsets x 64 band
       words faded by the GB line drawing that offset; road.s shade copies them to GROUNDRAM from
       the camera's half entry (DIST >> 4) every frame (grid: negative half entries = GROUNDRAM's end).
       Checked with offset-coded colours: screen line 236 reads offset ~16, 188 ~96, horizon ~184.
     Verified in VJ (~frame 3400): New York ground brown near -> black at the horizon, Michigan
     green near -> white (GB lines 108-136 the same range), signs coloured. ROM ebd8246b801a,
     arcade_check + champ + pause_quit pass.
     Then (2026-12-16, user: "le rendu de nuit et de brouillard n'est pas bon, les objets sur le côté
     de la route semblent léviter et de temps en temps on voit un fond uni entre la route et le
     background"):
     - Plain band at hill crests (NY brown, Michigan a purple line): the race ISR's sky phase BG
       table (+60, see HILL CRESTS) gave the ground's main colour / the panorama rows' colours;
       FADE courses: all FADE[k]. The ground past shade's 224 half entries (roadcol's G table) =
       FADE[k] too (was the unfaded bands); shade also covers the grid (half entry < 0 -> the
       GROUNDRAM end, wrap to 0).
     - Objects fade by distance as the GB: level = the GB frame index = 1 + 2 d / 7.5 (max 15), d =
       GB steps from the horizon spawn (0) to the car ($78) (PyBoy C6xx frames x C801 palettes):
       full colour except the last ~45 steps (olevels: per perspective step, line scale -> OP scale,
       buckets FB = scale >> 2). GPU 1P $f039d8 (Burnout's pre-scaled frames path, dead since
       PRESCALE was emptied; 20_tracks.py gpufade): descriptor +28 != 0 -> the record's descriptor
       = table[scale >> 2]. Per faded combo: variants (fade colour, then fadelv's levels, 15 too:
       Burnout's OP builder $f03dba takes +28 != 0 as pre-scaled frames -> noise), each with its own
       descriptor / template (10_cars SPARE 32 -> 128; blank type 158 < 256). CLUT: 2 bpp
       bitmaps (GB colours 1-3), 3-colour slots at 4-aligned offsets (FSLOTS: blocks 13/7/14, then
       entries 5-7 / 9-11 of racer blocks 1-6 (2 bpp cars use 1-3; racer 7 = block 0's 5-7) and
       block 0's 9-11 = 25 slots); in 4 bpp the OP ignores INDEX's low bits (a slot at block +4
       showed +0: the racers' colours), so the projectiles (4 bpp, widths shared by all courses)
       take a block start. Levels kept: New York 0/1/4/12/15, Michigan 0/4/12/15 (fadelv: closest
       to olevels; 0 = one shared fade-colour slot).
     - GPU store encoding: `store Rn,(Rm)` = reg1 Rm (address), reg2 Rn (gpu('store', 31, 22)).
     - shade moved from mdraw (VBlank, before the GPU restart) to road (each frame): with it in
       mdraw a full black line showed at the top in ~1 frame in 12 (0 in 36 after).
     Verified in VJ (TIME TRIAL ~frames 2600-4800, 2 x 18 captures): far objects black (NY) / white
     (Michigan), full colour nearer; crests dark / white down to the road; Arkansas unchanged.
     ROM dccb7a8b792a, arcade_check + champ + pause_quit pass. Not checked: missiles on these
     courses (4 bpp slot at block 13's start), ARCADE / ENDURANCE / CHAMPIONSHIP variants on screen.
     Round 4 (2026-12-16, user: "une ligne de lumiere a la moitie de la route" (New York), "le premier
     morceau de route ... reste dans [le noir / le blanc] au moment ou on arrive dessus"):
     - The track file has a look-ahead copy past entry n (entries n.. = the start's rows, base 0: the far
       palette); before the line the GPU reads it, not entry 0, and shade only wrote entry 0..: the start
       stayed black / white until the line. shade now writes both (a3 = TRACK + 4i for entry n + i).
     - New York GB line 109 is brighter (83) than 108 / 110 (62 / 65): the dashes outvoted the road in
       gbroadpal's per-line palette -> a light band mid-road. 20_tracks.py now replaces a line brighter or
       darker than both neighbours (by > 5) with the one above.
     ROM 02d89844f59d, arcade_check + champ + pause_quit pass; VJ New York 2800-4270, Michigan 2800-3300:
     no stuck stretch, no light band.
   - SUPER BURNOUT CLEANUP DONE (2026-12-03, user: "nettoyage des elements Super Burnout, garde le
     mode 2 joueurs"). Reachability: gbmenu leaves through the title's $a3a4, which sets $20ae = 0
     and $20ba = $204c (0 race, 3 TIME TRIAL; never 2); the pause quit sets $20ae = 0 too. The boot
     loop ($994254) then always runs race -> title: the track select ($9dd9b0), results ($9e11cc),
     $9ea89c, $9d02c0 and $9ed678 modules are never loaded (2P, $20ba 1, goes straight to the race
     as well). Removed:
     - 20_tracks.py ui9: the track select / results patches (records, Left/Right wrap, demo cycle,
       3 menu tables): both modules stay original, so build.py no longer stores patched copies
       (+165 KB free, 2132 KB). src/track9.s: only rec_a0 (race) and wrap_2052 (title) left
       (title sites $a368 = stub 1; title tables $1f1a0 / $1f0f8 kept: $9e46 is reachable).
     - 30_menu.py: the never-shown GB menu screens: 18 challenge screens (chal L_c: the sign
       select draws its own backgrounds from these captures) and the 9 TIME TRIAL course screens
       tt0-8 + TTREC + the TT header patch (13 OPTIONS patches per language now, OPTREC indices
       -1). Screen ids: T_CARD = 1, T_OPT = T_LANG + 6. tools/gbmenus.py still captures tt0-8
       (one-time asset step, harmless).
     Verified: arcade_check passes; OPTIONS (cursor cars, PRO / KMH values), TIME TRIAL sign
     select and a TIME TRIAL Mississippi race on screen.
     Kept on purpose: Burnout's original bytes in the cart (the cart is a fixed 6 MB, 2 MB free:
     blanking them gains nothing); Burnout's 68000 HUD code after $c26e (it also runs lap times,
     records $20a4/$20a6 and the message list $c1890: drawing and logic are mixed, the drawing is
     a few hundred longs per frame); the 2P GPU program and paths (user); Burnout's sound samples
     (the music / sound step).
   - ENDURANCE RULES (2026-12-03, user: "vas-y pour les regles ENDURANCE"). GB research (PyBoy from
     power-on, hooks at the elimination tests forcing the place): C1C4 = 3; 9 courses in a row,
     card scene $60 + 2j, race $61 + 2j, locations Mississippi Arkansas Oregon Missouri Nevada
     Michigan Alaska New York Hawaii (8 0 6 3 7 5 2 4 1, from the scenes' graphics loads); their
     OWN segment lists (119-161 segments, 6 CHECK POINTs evenly spaced). C52B place, C52C racers
     left (8 at the start), C52D end ($fe eliminated, $ff finished), C52E result. At each CHECK
     POINT (01:5286) and the FINISH (01:52c4): place = left -> the player is eliminated, else
     left - 1 (the last racer drops out). Won = left alone at the FINISH (POS 1/1, "1ST") -> next
     course's card (no podium). Eliminated -> tile wipe, "RETRY ? A=YES B=NO" stone sign
     (gradient, Dastardly's car) -> A = the same course again. After the 9th: the racer cheering
     on a pink-hills scene over scrolling text ("BONK! BONK! ..."), ~2200 frames, then the title.
     HUD (2e:705d): no TIME (it counts in ARCADE only), POS "n" "/L" (L = left), LAST when last,
     never FIRST.
     Port:
     - tools/gbtracks.py ENDURE -> build/gbtrack/enduranceK.bin (6 CHECK POINTs asserted).
       20_tracks.py SETS + 'endurance': 27 courses (slot + 9 x set), pick() stubs 3-way on $2152
       (0 TIME TRIAL / CHAMPIONSHIP, 1 ARCADE, 2 ENDURANCE: gbmenu go), roadcol.s ZTAB 27, road.s
       sidx. 1754 KB free (the set costs ~380 KB).
     - road.s (ENDURANCE): LEFT 7 at the start (Burnout races 7, the GB 8: one elimination less;
       the 6 CHECK POINTs bring it to 1 before the FINISH), eprog every frame: EPOS = place among
       the racers left (lap x lap length + distance), LASTK = the last of them; eliminated racers
       (OUTM bits) are parked 256 entries behind the player, speed 0. elim at kind 5 and at the
       line: EPOS = LEFT -> EOUT (car stopped, 2 s later the race is left as on TIME 0, RESULT
       $ff), else LEFT - 1 and LASTK parked. RESULT = EPOS (1) at the line.
     - hud.s: ENDURANCE POS = NTAB[n] + STAB[L] (40_hud.py: the GB "n" / "/n" tiles), LAST when
       n = L > 1, no TIME drawn (its label is part of the digit tiles).
     - gbmenu.s: $214a = ENDURANCE courses won + the one raced (0 = none; ENDSLOTS, 30_menu.py).
       Back from a race: RESULT 1 -> next course's card + race, after the 9th the title; else
       retry: the GB's RETRY sign (since 2026-12-04, was the course's card), A = again, B = quit.
     After the 9th: the GB's ending (2026-12-25, "ENDING AFTER ENDURANCE" in the JAGEMU part). 8 racers since "8TH RACER DONE" (n/8, as the GB).
   - CHAMPIONSHIP RULES (2026-12-03, user: "vas-y pour les regles CHAMPIONSHIP"). GB (PyBoy from
     power-on, RAM diffs around the podiums): C1C4 = 1; 9 courses in a row whatever the place:
     card scene $24 + 3j, race $25 + 3j, podium $26 + 3j (0:0272), locations Oregon Hawaii Alaska
     Missouri New York Michigan Arkansas Nevada Mississippi (6 1 2 3 4 5 0 7 8); the course
     scenes' roads (bytes 0, 1, 3 equal to courseK) with other bonus objects (more W, fewer
     pyramids, some parked cars). Points by place 100 80 60 40 30 20 10 0, scores CB23 + 2 x GB
     id (BCD words). Podium after each race: the 3 leading racers, then typed: the place's message
     (as ARCADE), "You earned N points in this race!" ($6621, code 7) / "You earned no points...
     Too bad!" ($671f), "You are in number P position, with T points..." + "NUMBER n: name /
     Score: S points" x 8 ($6879: 8 = P, 9 = T, $18 - 2(n-1) name, $19 - 2(n-1) score); after the
     9th also "You finished the Championship in number P position. You have a total of T points."
     ($6f6f), then the title (scene $3f: the ending if the player leads, 2026-12-25). Names: bank 2 $46a6 (per GB id 6 language
     pointers; $ff = next line; 0 Dastardly 1 Slag 2 Red Max 3 Penelope 4 Blast 5 Ant Hill Mob 6
     Perfect 7 Ruffcut). No TIME on the HUD (POS FIRST / n / LAST as ARCADE). A held: faster typing.
     Port:
     - gbtracks.py CHAMP -> championshipK.bin (asserted: the course road); 20_tracks.py SETS +
       'championship' (36 courses; pick() N-way on $2152); gbmenu go: $2152 = MSET[MODE] (ARCADE
       1, ENDURANCE 2, CHAMPIONSHIP 3, TIME TRIAL 0). 1305 KB free.
     - road.s top3 ranks the 7 racers (TOP3 moved to $2160, 7 bytes). hud.s: no TIME for sets >= 2.
     - gbmenu.s: $214c = courses raced (0 = none), SCORES $2170 (8 words by GB id), champ: points
       by TOP3 place (CHPTS), STAND (ids by score, ties: higher id), PPTS / PPOS / PTOT, podium
       (podbg + pplace + ptext 15/16, 17, after the 9th 18) -> next card or the title; quit (RESULT
       0) -> title. ptext: codes 7-$19 typed through subst (SUBBUF), a button held = 1 frame a
       character (the GB types fast with A held). 30_menu.py: PODMSG 15-18, PNAMES, CHAMPSLOTS.
     Shortcuts: 7 racers (the GB's 8th place, 0 points, is never given; one GB racer always 0).
   - TIME TRIAL RULES (2026-12-03, user: "vas-y pour les regles TIME TRIAL"). GB (PyBoy, scratchpad
     gbtt*.py): C1C4 = 2, alone; the clock C530:C531 (BCD min:sec) counts up, +1 s every 64 GB
     frames, max 99:59, HUD 2e:713a: OBJ bank0 58+2d digits at x 4 12 / 28 36, colon 6c at x 20,
     y 31 (no POS / TIME). W (01:51a4): with no item / roulette, item 4 (the last small turbo) at
     once and CB22 + 1 (BCD); CB21 = the race's Turbo bonuses (from the bank $31 record, 0:091a):
     16 20 14 20 14 15 13 14 13 per TT course. FINISH -> podium (scene $41) with the player alone,
     typed: $6125 "You have finished the race in MM'SS. There were N Turbo bonuses in this race.
     You picked up M Turbo bonuses during the race." (codes 4 5 6), then (2:739c) the time vs the
     course's record CB0F + 2k (9 x BCD m:s, defaults 3'05 3'10 3'10 3'20 2'40 2'50 2'40 2'40
     3'00): strictly better -> new record + $6422 "Congratulations, you did the best time!", else
     $6518 (empty). A button -> the TT course select (record shown M'SS on the sign) -> card ->
     race. No battery save (records in WRAM).
     Port:
     - road.s: TTF (VARS+78, .l) = VBlanks since the start (mdraw, both race ISRs: Burnout's race
       clock `$f1bb68` does not run in its mode 3), reset while `$c1b1e` != 0 before the line,
       frozen once RESULT is set; at the line TTTIME `$2158` = hud's TIMEV; bonus in set 0: ROUL
       $80, HELD 4, TTPICK `$215a` + 1 (cleared before the line).
     - hud.s ttime (set 0 instead of pos / time): TTF / 64 GB seconds as MM:SS (40_hud.py TTDIG /
       TTCOL from tools/gbhud.py tt(): `gbhud.py tt` updates hud.json; tile rows 0-6 dropped).
     - gbmenu.s: back from a race with $2152 = 0 -> ttend: RESULT 0 -> title; TOP3 = player, 8, 8
       (GB id 8 = an empty place: tools/gbpodium.py empty() char_8_2/3 from a whole GB TT race),
       podbg, ptext 19 (subst codes 4 time MM'SS, 5 TTW[TTC], 6 TTPICK), TTTIME < TTREC[TTC]
       (`$2180`, 9 words, GB seconds, TTREC0 copied at first boot) -> record + ptext 20; podwt ->
       ttsel. sload draws TTREC[k] over TT sign 10 + k: TTDIG 8x8 cells at TTD0 (sign row 104, x
       64 minutes, 80 / 88 seconds; 30_menu.py signsel asserts every capture = GB sign + these
       cells, from tools/gbmenus.py tt_digits(): signs with forced records -> sign_ttdK.png).
     Verified in Virtual Jaguar (recipe tt.json = tt8's title part + A A A + B held; GDB quick
     finish): clock 00:08 on the HUD (colon, no POS / TIME), podium alone + "best time", record
     9 s stored, the course select's Arkansas sign shows 0'09; a W picked counts (TTPICK 1);
     arcade_check passes. 1295 KB free.
     Not verified: the podium's 1st text on screen (shots fell on the 2nd), a whole TT race's
     time against the GB records (the blind B-held driver had not finished Arkansas at 03:39 /
     16000 frames: whether the GB records are reachable in the port is unknown); `$2180-$2191`
     assumed free of Burnout use (held over one race); 64 VBlanks = 1 GB s assumes 60 Hz.
   - 8TH RACER DONE (2026-12-03, user: "vas-y pour le 8e pilote", then "tout d'un coup"): 8 racers
     drive the GB's 8 cars (racer k car k, racer 0 the player's car p = $214e, racer p car 0; the
     Ruffcut / Red Max swap is gone). Burnout's 7-racer assumptions (race module, build/race.asm):
     - Racer structs moved $6ba0c (7 x $a4, then the palette descriptor $6be88) -> RBASE $b0440
       (build.py; old objects file area): patches/90_racers.py (runs last) disassembles the
       original module (tools/rdis68.py disasm()) and rewrites the 252 absolute 68000 operands
       (+1 under 40_hud's bra.w) and 4 GPU movei; module entry $8000 -> a cart stub clearing the
       array. Our code uses RBASE (road.s, hud.s, carpal.s seqbase; tests RB).
     - 90_racers.py, then: `$828a` move.w #7,$6e4c0 (opponents; TT `$82a2` 0) -> the GPU 1P racer
       loops (f0315e, f03420) and 68000 $91ec $9db0 $b834 $d188 take 8. moveq #6 -> #7 at $998e
       (line), $be42 (race-start init; speeds $c0b0 have 8 words per course), $bf18 (grid), $d83e
       (place $6e4c2 1-8); $9d6a #2 -> #3 (pace of racers 4-7). $9d02's 7 unrolled `bsr $b708`:
       the last lea / bsr -> jsr a stub doing two. Grid: $c230 (7 x (dist, x), 20_tracks.py
       scaled) copied to the cart + an 8th place (8 x the first's distance, x -$7800); `$bf0c` lea
       -> racer 7 (filled backwards); the player's place $20c8 = RACERS (50_road.py).
     - Palette: Burnout's $be14 (7 words, code after) gives racers 0-6 CLUT blocks (rotated by
       $204e; descriptor +$10 = OP phrase 2 high long += block << 9 at $bde8). Racer 7 uses
       entries 4-7 of block 0: its 4 descriptors (10_cars list entries 7 / 15 / 23 / 31) get
       INDEX + 2 (+$80 to the long: 2 bpp, INDEX = CLUT index / 2) at build time; carpal writes
       its colours at $bae7a (entries 5-7).
     - 10_cars.py: car 7 has its own frames (no shared region; 6608 bytes left in the old bike
       area); carpal N = 8. Ours: road.s top3 / eprog / vdesc 8 racers (top3: the racer with car
       0 = $214e, not $204e), LEFT = 8; hud.s POS cap 8 (40_hud POSTAB FIRST, n/8, LAST); gbmenu
       champ 8 places. $204e (Burnout bike: stats tables) stays 0-6 (Red Max -> 2).
     - Left at 7 (all off since 2026-12-24, never run: JAGEMU): engine sounds $e0b2 (DSP voices 10-16, voice 17 is another sound:
       racer 7 silent), the CLUT flash $9dc6 ($9de0 -> moveq #6: entries 13-14, unused by the 2 bpp
       cars; $9ef6 / $9eda keep 7 entries), Burnout's HUD map dots $edb6 and place graphic $d85e
       (hidden by the GB HUD; place 8 jumped to a junk address: off since 2026-12-23, JAGEMU).
     Verified in Virtual Jaguar: arcade_check passes; ARCADE race: 8 racers move ($6e4c0 = 7,
     place 8/8), racer 7 teleported beside racer 1: Red Max's car in its own colours; player
     Red Max ($214e forced 7): racer 7 drives car 0; GPU sort buffer `$f03f30` (48 entries before
     the `$f03ff0` flags) held 8 entries max over a whole race; TIME TRIAL alone, record stored;
     CHAMPIONSHIP: TOP3 = 8 ids, scores 100..10 / 0 over the 8, the next race starts.
     Not verified: a podium / standings screen with 8 names, ENDURANCE eliminations down from 8,
     2 players (not used).
     - BRIDGES (user: "il manque les zones où l'on passe par dessus l'eau"). GB: segment byte 3 =
       surface per third (table 01:641c, 3 bytes per value); type 2 = a bridge (Arkansas / Oregon
       logs over water, Missouri grey planks over a dark chasm, Nevada (not Michigan): a level
       crossing, the rails across the whole width, done 2026-12-02: see ROAD SEAMS). Types 1 (slot 8), 3 (slot 2), 4 (slot 1): other
       surfaces, not looked at. A data step q is under the car at q + 120 (as the objects;
       measured: the water reaches GB line 125 at q + ~106). tools/gbsurface.py (PyBoy, ARCADE, A
       held, sprites off) -> build/gbsurface/waterK.json (ramp: the ground's 40 colours under the
       bridges at line 120; depth: steps of bridge ahead in the screen) + waterK.png (the car at a
       bridge's start). 20_tracks.py: bridges() (entries), roadtex(k, src, depth) unprojects the
       planks with the road's geometry (lines up to depth: short bridges give a short tile), rows
       tp.. for the bridges' entries; GROUND is now the course's ground PER HALF ENTRY (GPU
       r23 = loadw($100000 + ((r9 << 12) >> 15)), `shlq #22 / shrq #23` -> #12 / #15), built by
       roadcol at race start from the G / W ramps and the course's bridge list (ZTAB, 18 courses,
       index slot + 9 in ARCADE), up to 2 (n + 256) words, its last 1 KB = negative distances (the
       grid). `$100000-$120000` is unused in races (only `$10000a` appears, as a value).
       Verified: Arkansas bridges 1 and 2 (water + logs between the red posts), grid.
       Shortcuts: the GB bridge is wider than the road (here the planks stay within the road's
       width); one plank snapshot (no palette motion); Missouri / Oregon not looked at on the
       Jaguar.
   - (OLD, replaced above) GB PERSPECTIVE first version (2026-11-30, user: "corrige la
     perspective pour coller au GB"; 20_tracks.py PERSP = 4). Burnout's GPU 1P perspective table `$17fa0`: 420 depth steps of 3
     words (distance ahead of the camera in position units, 2 scales: road width / object scale per
     screen line), distances 0..13313 (416 entries), then a 0. The camera = the player's position
     (GPU `$f033e2`: +$40 = +$24); racers are drawn `$12c` units ahead of their position (`movei` at
     `$f03534`, `$f03634`+6 = `$f0363a`). Changes: table distances / 4 (horizon at ~104 entries = one
     GB segment, line widths and scales kept); racers' `$12c` / 4 (else the player's car rises up
     the screen); the drawn bend x 4 (loader `$f03c6c`: heading r1 += curvature << 8 per entry
     crossed, lateral step per depth step from table `$13fa0`; `shlq #8,r21` at `$f03c90` -> #10;
     physics untouched); roadtex samples entry j at 4 x its distance (tile now 8 rows); the
     starting grid `$c230` offsets / 4 (the field stays in view); road.s projectile back to 2
     entries / frame, target within 120 entries, hit within 3. Verified in Virtual Jaguar against
     the GB at 4 places of Arkansas ARCADE (same curves, objects growing in the last part as on
     the GB, the car at its place), the grid before the start, a projectile hit. Not scaled: the
     sprite-part offsets of the crash / start sequences (GPU `$f035c6`), the camera heading stored
     at +$48 (horizon scroll in curves), the 2P program (parked).
   - OBJECT SIZE FIX (2026-11-30, user: objects still misplaced, W a bit too big): objects were
     ~2.8x too big for the GB: a GB pixel of an object was SC = $e0 against 2 x $28 for a car
     (GB frames x2 with the racers' descriptor scale $28). SC = $50 now: a W (16 px) is half a car
     (30 px) as on the GB, and the big roadside objects no longer spread onto the road (that
     was most of the "misplaced" look). Checked against the GB at 3 places (Arkansas ARCADE,
     car centred and stopped): pink posts / rock / tree, W at the car's right, the bridge posts
     on both sides. The perspective difference above remains.
   - START LAST (2026-11-30, user): Burnout's grid ($c230: 7 places, 1 front .. 7 back) gives the
     player place `$20c8` = 4 (`$bf00`, not in 2P); 50_road.py sets 7: POS LAST at the start, as
     the GB's ARCADE. Verified in Virtual Jaguar.
   - NIGHT FADE FIXED (2026-11-30): Burnout track 0's per-frame routine ($6e496[0] = $102b8) is a
     sunset script (waits 1200 frames, then fades the colour tables $ba2d0.. to night through
     $10434, racers' +$5c = $20, CLUT $f005e0): slot 0 (Arkansas, ASSETS 0) now gets track 3's
     empty routine ($102a4: bra $1042c, as tracks 3-7). Verified in Virtual Jaguar: Arkansas in
     daylight at 50 s and 90 s of race (it went dark at ~25 s). This was the "darker sky and
     purple/green speckled road at start +1500 frames" seen earlier.
   - LAT FIX: LAT = 48 * EDGE / (88 * 128) ~ 236 (was 1000). The GPU draws an object at x/2 *
     scale from the road centre and a racer at -(+$28 >> 8) * scale; Right = +$28 negative
     (verified: Right held -> -EDGE). So ALL objects (roadside too) moved ~4x closer to the road,
     as on the GB (roadside x = $70 = 1.27 x the road edge). Screenshots look GB-like (trees at
     the road edge, W / pyramids on the road); the user has not seen it yet.
   - Contacts (road.s, chained before hud.s at `$c268`, every race frame): table per slot (cart,
     8 bytes: entry, kind, GB x, offset in the objects file, type, half-width = b/2 above), each
     entry tested once when the player's entry (+$24 >> 5) reaches it, with g = -(+$28) * 88 /
     EDGE; nothing while the crash timer +$6e runs. Effects: W (and pyramid for the Ant Hill Mob)
     -> type BLANK (the last GFX type, 16 transparent px; restored at the next lap) + HELD
     (`$161e26`.w, 0 = none, cleared before the line) = ITEMS[GB id][random 0-15] if none held
     (01:55af tables, no roulette animation yet); pyramid / vehicle -> Burnout crash `$d4b6` (the
     speed > $500 test of `$d4ac` skipped, as the GB explodes at any speed); bushes / posts ->
     speed 0; ramp: nothing (shortcut). Burnout's own object collision (`$d3f2`, descriptor +32
     lists) ignores the GB descriptors (+32 = 0).
   - Verified: bridge posts on the side the car is (speed 0 twice per bridge), pyramid explosion
     (crash timer 225), W picked up (type 119 = BLANK, HELD = 4 / 7 / 11 / 13 over runs), centred
     car (GDB writes +$28 = 0) takes the 3 W of the first 2700 entries and no pyramid; a build
     with the explosion disabled had no crash (the crash is ours). Not verified: vehicle, bushes
     (same code paths), the lap restore, the look-ahead copies past the line (stay shown).
   - Test helpers: now in test/ (vj_script.py, vj.sh, vj_ram.py, arcade_check.py: see Tools).
   GB ITEMS (2026-11-30, read in 01:53fc / 01:545d, measured in PyBoy):
   - Roulette 01:53fc (every frame): C1F1 = 0 none, 1..127 rolling (+1 per frame; every 16 frames
     C1F2 + 1; C529 = 01:55af[C1C3 * 16 + C1F2]), bit 7 = READY (sound $0f). The B handler
     (01:542d) only runs when C1F1 bit 7 is set (it is the `jr c` of 53fc), new press (FF95 bit
     1), not while TIME 0, C52D (race over), C1FF, C526, C534. A W while C1F1 != 0: no new roulette.
   - Uses (C529): 1 TURBO (C1D0 = $ff frames, C1D1:C1D2 = 255, message 8), 2 / 3 / 4 = 3 small
     turbos (C1D0 = $40; 2 -> 3 -> 4 -> none), 5 / 6 / 7 = 3 projectiles kind 1 (C1FC = 1, sound
     $10), 8 / 9 / 10 = 3 projectiles kind $ff (sound $11), 11 = C1F4 $d0 frames + turbo (message
     6), 12 = C1F3 $b0 frames (message 7), 13 = C1FB $78 frames (01:5b6a: the rival's pacing
     C50A = 0, C518 = 1: opponents stopped). Turbos 1-4 refused while one runs; projectiles while
     one flies. Turbo (0:2c65): C1D0 counts down, then C1D1 -= 4 per frame; C1D1 is added to the
     car's progress (01:415f), not the speed shown: steps per frame C1DB 2 -> 3, i.e. +255 on a
     speed of 472 = +54%. C1F3 / C1F4 = protections: road objects 2-4, 7, 8 and the car-car
     explosion (01:4470) ignored. Projectile (0:0ec0, 01:5b82): C1FD distance $77 -2 per frame
     (60 frames to the horizon), C1FE lateral homes 3 per frame on the rival (C517), hit = the
     rival stopped (C518 = $01 / $81 by kind, C50A = 0). Images 31:56e0 / 31:5701 (bank $1b),
     attr $0e = OBJ palette 6 (the HUD's): value 1 orange, 2 blue-grey, 3 black (read on screen).
   - BONUS icons: bank0 tiles 4n, 4n+2 (n = C529; 0 = "00"); the game sets OBJ palette 7 per item
     (2 own colours + black). Icons: 1 mushroom, 2-4 arrows (3/2/1), 5-7 flames, 8-10 rockets,
     11 green face, 12 ghost, 13 jellyfish.
   ITEMS ON THE JAGUAR (2026-11-30, src/road.s `items`/`use`/`missile`, 40_hud.py + hud.s `item`,
   tools/gbhud.py items, 20_tracks.py MISS + missile entry, 50_road.py). Verified in Virtual
   Jaguar (Arkansas, items forced through GDB writes of HELD / ROUL):
   - State at `$161e26..` (road.s VARS): HELD (= C529, shown by the HUD), ROUL (C1F1), RIDX,
     BOOST, BV, SHIELD, FREEZE, MT/MK/MPOS/MX (projectile), MOFF, PAD; cleared before the line.
   - (Since 2026-12-13: A fires, C brakes, see "USER TEST FIXES 2026-12-13".)
     Fire = C (pad column `$81fb` bit 1, new press, 50_road.py FIRECOL). `$2054` = $0106 in races
     (A brake, B accelerate, C function 0 = a speed bonus when `$20dc`): C's `st.b` at `$a2fa`
     is nopped. Not while the player crashes.
   - Turbo: DIST (+$24) += BV * 7 / 16 per frame (+54% at full speed): verified (gains ~110
     entries/s on the opponents). Freeze: racers 1-6 speed 0 for 120 frames: verified (gap 439 ->
     39 entries in 3 s). Shield: SHIELD frames, road contacts 2-4 / 7 / 8 ignored (NOT verified;
     shortcut: Burnout's own racer-racer crashes are not blocked).
   - Projectile (first version; NOW 2 entries per frame, target within 120 entries, hit within 3
     entries, since the GB perspective: road.s): 60 frames, MPOS = player + 6 entries per frame of flight (the Jaguar sees ~400
     entries deep: 2 per frame never reached anyone), homes 3 GB units per frame on the nearest
     opponent within 400 entries, hit within 8 entries (> its step) and 24 GB units -> that
     racer's Burnout crash (`$d4b6`). Verified: a racer placed 150 entries ahead crashed (timer
     225). The two kinds only differ in image (GB: the rival's reaction $01 / $81).
   - Drawing: the objects file ends with a MISSILE ENTRY (pos $fffe, BLANK type) before $ffff;
     MENDS[slot] = its offset, reset before the line. While flying: type MISST[slot][kind], x =
     -MX / 128, moved to MPOS >> 5 by swapping with its neighbours (sorted order kept; the first
     shot moves it ~1500 entries = one long frame). So an object of the contact table sits at its
     offset or 6 bytes HIGHER once the missile entry moved back past it (road.s `find`; it looked 6
     bytes lower until the 2026-11-30 audit: after a shot, a W pickup hid the object before it).
     Fire (C) is read every frame (PAD was only updated while an item was ready: the first press
     after a new item was ignored). Missile types: 2 combos per slot (pal -1 = MISSPAL in
     20_tracks.py opal); with no CLUT room their pixels take the nearest block colours.
   - HUD: BONUS value = ITEMT[HELD] (2 tiles) at (71,12) (79,12), own colours in CLUT 254-255
     (40_hud.py ICON; portraits now limited to 241-253), rewritten every frame from ICOLS.
     Verified: rocket icons 3 / 2 / 1 / "00" as the shots go, roulette icons cycling.
   GB RULES RESEARCH (2026-11-30, PyBoy full races from build/gb_race.state + disassembly):
   - Modes (title menu 23:797c): ARCADE C1C4 = 0, ENDURANCE 3, CHAMPIONSHIP 1, TIME TRIAL 2.
   - A GB race is ONE pass of the course's segment list (no laps; the "LAP" ring = progress):
     Arkansas ARCADE 156 segments, ~11200 frames (188 s) A held; ends at the FINISH object (kind
     6, 01:52c4: C52D = $ff, C52E = C52B the place). TIME (C52A BCD) -1 every 64 frames in ARCADE
     only (2e:700d), +65 (max 99) at each CHECK POINT (kind 5, 01:5275); TIME 0 (01:425a) = lost.
     After the race (01:4007): ARCADE qualifies with C52E - 1 < 3 (places 1-3); ENDURANCE needs
     C52E = 1 and its FINISH / CHECK POINT eliminate the last (C52C = racers left, C52D = $fe);
     TIME TRIAL its own path. C52B / C52C = "n" / "/n" on the HUD (n/8).
   - ARCADE HAS ITS OWN 9 COURSES: scenes 6 + 3j (j = challenge order FUN Arkansas Missouri
     Mississippi, SUPER Nevada Alaska New York, CRAZY Oregon Michigan Hawaii; checked on the
     panoramas and the TIME start values), 156..214 segments, 2 CHECK POINTs (patterns $6c / $71 /
     $73) at 1/3 and 2/3. The scenes $42 + 3k (and $23..$3b) = the other modes' courses (no CHECK
     POINT), the ones the port used so far. Lists are built at load (not raw in the ROM).
   - End screens: FINISH (+ a big "1ST" sprite when first), a tile wipe, then a PODIUM screen (top
     3 cars cheering) with a scrolling text box: "Too bad, you only finished number 5. Try again?
     A=Retry / B=Quit" or "Congratulations, you have finished this race FIRST! Speed on to your
     next challenge!" (build/gb_end_lost.png / gb_end_won.png, from build/gb_prefinish.state).
   GB RULES ON THE JAGUAR (2026-11-30; user: both course sets, one pass, GB pace). Verified in
   Virtual Jaguar on ARCADE FUN Arkansas:
   - tools/gbtracks.py also writes build/gbtrack/arcadeK.bin (location K). 20_tracks.py builds 18
     courses: SETS ('course', 'arcade') x 9 slots, index slot + 9 * set; two track tables and two
     sound-zone tables, picked at `$8080` / `$e4dc` by cart stubs testing `$2152` (gbmenu `go`: 1 in
     ARCADE). The horizon blob is shared by both sets. 599 KB free.
   - Course = the segment list up to the FINISH object (segments()), so Burnout's line = the GB
     FINISH; laps `$2058` = 1 (gbmenu `go`). The FINISH banner is drawn (no contact; it was NOT
     until 2026-12-01: e = n was filtered out, now at n - 1).
   - ALL objects now come from the ROM streams (roadside too, x = +-$70 -> +-550): exact frames;
     tools/gbobjects.py's measurement (objects.json) is no longer used or built. Objects' CLUT:
     blocks 13, 7 and 14 (Burnout's HUD block; up to 39 colours on Oregon ARCADE); with no room,
     nearest colours (a build warning).
   - GB PACE: Burnout moved ~4x farther per frame than the GB at the same speed shown; the GPU 1P
     racer loop's forward move is divided by 4 (`sharq #15,r2` -> #17 at `$f03208`, 20_tracks.py
     PACE = 2; road.s turbo / 4 too). Arkansas ARCADE: ~152 s of race clock (GB ~188 s A held),
     TIME 89 -> 36 -> CHECK POINT 93 -> ... -> 55 left at the line.
   - road.s: CHECK POINT (kind 5, on passing, no lateral test) TLEFT += 65 (max 99); hud.s no longer
     adds 65 per lap. `rules`: RESULT `$2154` = Burnout's place `$6e4c2` when LAP >= `$2058`; ARCADE
     TIME 0 (race clock running): speed 0, 120 (since WIPE: WIPEN 228) frames later RESULT = $ff and the race is left as by
     the pause menu's quit (`$20ae` 0, `$20ac` $ffff, `$c1b18` 1, `$c1b1a` $ffff).
   - gbmenu back from a race in ARCADE: RESULT 1-3 -> next course (or the title after the 3rd);
     else `$2146` - 1 and `retry`: the same course's card, A = again, B = quit (title).
   - Verified: one pass, set 1, 2 CHECK POINTs; 4th -> the Arkansas card (retry); TIME forced to 2
     -> car stopped, race left, RESULT 255, card; place forced to 2 (GDB) -> Missouri ARCADE (slot
     3, `$2146` 2) raced next.
   - Shortcuts: (Burnout's results and record NAME ENTRY: removed 2026-12-01, boot loop
     `$9943be`); TIME keeps counting after the line; Burnout places are n/7 (ENDURANCE /
     CHAMPIONSHIP / TIME TRIAL rules: their RULES entries).
   GB PODIUM (2026-11-30). GB 02:724e (ARCADE): 1st text = place message (tables $4b18 / $4c3b /
     $4d52 / $4e84 "number" + place, 6 language pointers each, CA9C = language), 2nd text: place
     >= 4 -> "Try again?" ($503a) and the same course (C1A0 - 3); after FUN (scene $0f) / SUPER
     ($18): the cup ($50ff / $53d0; CB03 / CB04 = cup won), + "Get ready for the CRAZY CUP"
     ($520e / $54eb) when the other cup is won (CAEE); after CRAZY ($21): $56b9, or with GB id 1 /
     3 / 7 / 5 (CAD5 bit 0 / 6 / 4 / 2 not set) the unlock texts $5ecf / $5a22 / $5c6c / $57d4;
     else "Speed on to your next challenge!" ($4f6e). Text bytes: lines end with 0, 2 = the place
     digit, 1 / 3 / $ff end. Box: map rows 15-17, 18 columns, tile = char + $60, ~6 frames a
     character, scrolls up a line when full. 02:756e: CB00-CB02 = places 1-3: the 3 leading
     rivals (C50F..) with the player (C1C3) at his place; each racer = BG tiles 4x8 (32x64 px)
     at map $9848 / $9863 / $988d, not animated.
   GB PODIUM ON THE JAGUAR (tools/gbpodium.py -> build/gbpodium: bg, char_I_P (id I at place P,
     opaque with the background behind), font_C; 30_menu.py podium(): one 90-colour palette,
     PODBG (packed screen), PODCH (24 x 2048 bytes raw), PODFONT (96 x 64), PODMSG (15 kinds x 6
     languages from the GB ROM), UNLK; gbmenu.s podium / ptext / glyph / pscroll / cupmsg; road.s
     top3). Verified in Virtual Jaguar: TIME out -> podium Penelope / Army Surplus / Ant Hill Mob,
     "...finished number 7 / Try again? / A=Retry / B=Quit"; 1st (warp) -> Slag on top, "...this
     race FIRST! / Speed on to your next challenge!"; `$2146` forced to 3 -> "...won the FUN Cup."
   - road.s top3 (at the line or the TIME out): RPOS `$2156` = Burnout's place; TOP3 `$2158` (3
     bytes) = GB ids ((1 - car) & 7) of the 3 leading racers by lap x lap length + distance;
     racer 0 = car `$214e`, racer `$204e` = car 0, racer k = car k.
   - gbmenu back from an ARCADE race: podium (2nd text: retry -> A = again, B = quit; else
     cupmsg) then as before. CUPS `$215c`: bit 0 FUN, 1 SUPER won, 2 CRAZY unlocked (both won;
     cleared at the language screen = cold boot): CRAZY's A refused while bit 2 is clear (FIRST
     CRAZY = Oregon now). CRAZY Cup won with Slag / Penelope / Ruffcut / Ant Hill Mob sets `$2150`
     bit Dastardly / Perfect / Army Surplus / Red Max (the GB unlock rule) with its text.
   - VERIFIED 2026-12-19 in Virtual Jaguar (test/vj_ram.py cup warp set=2148:C,215c:K,214e:R): SUPER
     won with FUN won -> "the SUPER Cup. Get ready for the CRAZY CUP!", CUPS 1 -> 7; CRAZY won with
     Slag -> "unlocked the MEAN MACHINE", `$2150` $55 -> $57; with Penelope -> "TURBO TERRIFIC",
     $55 -> $5d; Slag again ($57) -> "won the CRAZY Cup.", $2150 kept; cold boot: CRAZY sign
     LOCKED, its A refused.
   - GB SCREENS AFTER A CUP (found 2026-12-19, PyBoy; PORTED 2026-12-19, see "PASSWORD SCREEN AND
     ENDING" below): 02:737b stores CAEF = the unlock
     set as a 4-bit code (CAD5 bits 0 / 6 / 2 / 4 -> bits 0-3) when the CRAZY CUP is announced
     (FUN + SUPER won) or a racer is unlocked; CRAZY won sets CAEF $fe first. Scene 6 (0:0666,
     after the podium) calls 06:4000: CAEF 0-15 -> scene $7f + code = PASSWORD screen (Muttley
     holding a sign "PASSWORD" + that code's password, e.g. TDHZGBB; waits for a button), then CAEF
     $fe (code != 0) or $ff; CAEF $fe -> scene $78 = the ENDING: the player's racer drives on a
     scenery with a scrolling text of its own ("...Penelope Pitstop is the classy winner of the
     Wacky Races."), scenes $79 / $7a credits (Dastardly + Muttley picture, "AN INFOGRAMES
     PRODUCTION", PROGRAMMED BY, ART BY, DESIGN), $7b THE END (the Mean Machine, a dust cloud),
     then the title (a button skips). Scene table bank $31:$5d6a (records of 6 bytes, $ff, handler).
   - PASSWORD SCREEN AND ENDING (user 2026-12-19: "porte l'écran PASSWORD et la fin du jeu";
     validated by the user 2026-12-19, committed). tools/gbending.py (PyBoy, state cached per language before its A, C1A0 = 5 / CAEF /
     C1C3 forced when the language screen ends) -> build/gbending: pw0-15 (language-independent:
     checked in French), the ending's bands from a sprites-off run (hills rows 26-103: 1 px / 2
     frames, ground 104-127: 1 px / frame, both 256-periodic; THE END: hills, ground 104-143, still
     after frame 192), its text strip per language and GB id (rows 132-139; the bar blank until F0,
     the GB writes the letters as they enter, then 1 px / frame; edge columns not sampled: written
     late), the car / THE END sprites = the OAM-rendered mask of the previous frame with the screen's
     colours (deduped by content), credits = a clip (white, fade: 133 frames) + 26 pages (256 frames
     each; credits and THE END are language-independent). GB measured: A skips the credits to THE
     END, nothing skips the ending / THE END; any button ends PASSWORD; songs (0:0078): PASSWORD 1,
     ending + credits 6, THE END 5 (tools/gbmusic.py MENU + 6, 5: their waves logged); after a cup
     (not CRAZY) the GB's scene 6 = the challenge select with its cursor cleared (06:403c CAE9 = 0):
     FUN (the port went to the title before).
     30_menu.py ending(): one palette (ending + THE END), the bands' columns per frame = formulas
     checked on the capture (ESCN / TSCN), car records continued by their period for the longer
     texts; RAM $100000-$130000 (ending: bands, text $10b000, car $10f000; THE END over them).
     gbmenu.s: .qq keeps cupmsg's kind (CUPK) -> pwshow (kinds 7 / 9 / 11-14: screen T_PW + code from
     $2150 bits 1 3 7 5) -> CRAZY won: ending (white, efr raw objects per frame: 2 bands + text +
     sprite, credits clip + pages, THE END, title); other cups: chal on FUN.
     Verified in Virtual Jaguar (vj_ram cup warp set=...): CRAZY with Slag -> unlock text, PASSWORD
     TDHZGBB, ending (bar blank first, BONK! text), credits pages, A -> THE END (car + words, the
     crash's pile), title; SUPER with FUN -> PASSWORD BLDFMTZ -> challenge select FUN; CRAZY again
     (no unlock) -> the ending at once; Penelope in French -> her car, French text. arcade_check,
     champ, pause_quit pass (ROM 0efdebff2f76). Not checked: the music (no audio dump), the GB's
     white / fade timings frame by frame (white ~16 frames before the ending, cut to THE END).
   - WHEELS AT FULL SPEED + MISSOURI'S 4th W (user 2026-12-19: "à pleine vitesse quand on ne tourne pas,
     on ne voit plus l'animation des roues"; "Missouri, arcade, 4 W mal alignés au lieu de 3"; fixed,
     validated by the user 2026-12-19, commit 7e6f96c). Wheels: Burnout's top-speed tuck ($95d2: straight, |lean| < 4, speed >= $a40 ->
     sequence $1a6c8 held on its first step) froze the car on one c0a image; the GB has no tuck:
     10_cars.py never starts it ($95e2 -> bra $9618). Polled: +$30 stays 0 up to speed 3600.
     4th W: in the challenge's 2nd+ race, a stale MDRAW = 1 of the previous race let mdraw move the
     missile entry 24 places (one frame, offset 0 -> 144) during the load; road.s's pre-line clear then
     reset MOFF to 0 (MENDS), so restore / finish took the entry at 144 (the missile, e = 773, x = 0)
     for Missouri's 3rd W and gave it type W: a W on the road's centre at 773 (any course raced 2nd or later could double its 24th object so, centred). Fix: before the line MOFF is kept and mdraw brings the
     missile entry back to the file's start (target 0); MENDS (always 0) removed. road.s never writes
     MOFF before the line (its clear skips it: a saved copy written back could undo an mdraw move made
     by the VBlank ISR in between; review 2026-12-19). Verified (GDB dump of the objects file,
     Arkansas warped -> Missouri): 3 W, as the GB's diagonal (PyBoy capture). New check
     `arcade_check.py race2` (ARCADE's 2nd course: each on-road object of Missouri's first 1000
     entries once in RAM): fails on the old ROM ((773, W) twice), passes now. Then (user 2026-12-19:
     "la route tremble" while the wrench screen slides off, until the countdown): MDRAW set every
     frame before the line ran mdraw every VBlank there, and the road (left columns, still car) came
     out in 2 alternating states (12 captures, frames 1590-1700: old ROM 1 state, that build 2). Now
     MDRAW is set before the line only when MOFF != 0 (the repair case): 1 state again. arcade_check,
     race2, champ, pause_quit pass (ROM c76f1b58ba38; champ dropped its GDB connection once out of 4
     runs: the emulator's stub, no check failed).
   - AUDIT FIXES 2026-12-19 (user: "corrige les 5 points"; committed): (1) a fresh checkout's
     build failed: build.py gb_assets never ran tools/gbsurface.py (build/gbsurface, 20_tracks.py)
     nor tools/gbmenus.py (build/gbmenu, 30_menu.py), and gbmenus.py main() did not make the signs
     (tt_signs, then signs: it reads sign_ttK, then tt_digits; run by hand before): both added (sentinels water8.png,
     sign_ttd8.png). main()'s 2 ARCADE card runs (card0 FUN Arkansas 15 KM, card7 SUPER Nevada)
     removed: they overwrote modes()'s TIME TRIAL cards, the ones the validated ROM shows (18 KM).
     DONE after (user 2026-12-19: "corrige la distance des cartes selon le mode"; validated, committed): the
     GB card shows the mode's own distance (its courses differ): TIME TRIAL = CHAMPIONSHIP (the same
     roads) Arkansas 18 Hawaii 20 Alaska 19 Missouri 20 New York 16 Michigan 17 Oregon 15 Nevada 15
     Mississippi 18; ARCADE 15 21 18 15 18 20 19 17 16; ENDURANCE 16 14 13 15 13 14 15 13 15 (km,
     location order). Card scenes: ARCADE 7 + 3j, CHAMPIONSHIP $24 + 3j, TIME TRIAL $43 + 3j,
     ENDURANCE $60 + 2j (j = the mode's course order). tools/gbmenus.py cards(): cardAK / cardEK.png
     from the race state (C1A0 = scene - 1, PC = 3DB8; checked: the TIME TRIAL scenes give modes()'
     cardK pixel for pixel, settled from frame ~70). 30_menu.py: 27 card screens (TIME TRIAL, ARCADE,
     ENDURANCE), CARDS = 36 ids by gbmenu MODE x 9 + slot (CHAMPIONSHIP -> TIME TRIAL's); gbmenu.s card
     indexes it (+83 KB of cart, 1502 KB left). Verified in Virtual Jaguar: ARCADE Arkansas 15 KM,
     ENDURANCE Mississippi 15, CHAMPIONSHIP Oregon 15, TIME TRIAL Arkansas 18; arcade_check (3 modes
     at once), pause_quit pass (ROM dd8dba1a1f9e). (2) the GBC ROM: one path
     (tools/gbrace.py ROM, SHA-1 checked as Burnout's; PyBoy imported in its boot() only: the
     patches import it for ROM), the 7 copies (tools, patches) use it.
     (3) gbmenu.s / hud.s: RESULT, CDF and STW (moved to ram.inc) instead of $2154 / $161e1a /
     $161e1e. (4) tools/gbobjects.py: only the ROM readers 20_tracks.py uses (its PyBoy roadside
     measurement, build/gbobj, unused since roadside() decodes the ROM: deleted). (5)
     arcade_check.py: ports + 2 champ / + 4 race2 (the modes can run at once).
     Verified: the ROM is unchanged (c76f1b58ba38: the regenerated cars, courses, scenery, menus and
     signs are the same bytes); the 3 arcade_check modes pass at once; a build from the tracked files
     only (empty build/, ~45 min) runs to its end and gives the same ROM but for one strip,
     rs_text0_11 (Red Max locked, English: ~4 px of phase), as racer_scene's cache (shortcut) keeps
     this tree's 2026-11-29 capture.
   - GB MENU SOUNDS (2026-12-19, user: "porte les sons des menus"). GB (PyBoy trace of 21:4015, every
     bank 0 call of it: 0:0306 / 030b / 031a / 06df, B = id; analysis/disasm): menu effects are bank
     $21's (its effect table 21:6a78, loaded at 4de9 as bank $20's 7d6e): 20 cursor (language 01:6e7b
     / 6e8d, title 23:7958 / 796a, racer select 39:5b54 / 5b67, sign selects Right 06:441e (TIME
     TRIAL's Left: none), OPTIONS rows 01:719f / 71b1, PASSWORD letters and cursor 01:70cc-710e); 21
     (OPTIONS: DIFFICULTY / SPEED value 01:71d9 / 71f7, PASSWORD typed 01:7213, a wrong password
     01:714b; a right one: none); 22 the sign falls / 12 it lands (01:6fd9 / 6fe9, animation scripts:
     the intro's language sign, IFR 986 / 1043 = song 1 + 77 / + 134; the TIME OVER / RETRY sign;
     OPTIONS' sign too: ported 2026-12-20, SMALL GB GAPS CLOSED). No sound on A / B elsewhere.
     tools/gbmusic.py log_sfx(bank, ids) -> msfx12/20/21/22.bin (race effects and waves unchanged,
     byte for byte); music.s: the effect player shared by MENU 1 (state MSFXV $146700, request
     MSFXQ = $100 + id: src/ram.inc; menuin clears it, the race overwrites that RAM); 60_music.py
     its SFXS; gbmenu.s FXMOVE / FXSET / FXFALL / FXLAND at those events (fall: wy 0 -> > 0, -> 144).
     Verified in Virtual Jaguar (GDB poll of MSFXV): intro fall + land, language Down/Up, title x4,
     OPTIONS row / DIFFICULTY / PASSWORD / letter / wrong password, racer Right/Left, challenge Right,
     TIME OVER fall + land: each its stream, in order. arcade_check (3 modes), pause_quit pass (ROM
     2cbf4b082c9a). arcade_check champ: its warp to the line is now repeated until it holds (written once,
     it was lost 4 runs out of 5: a GDB write during the race's own position update).
   - GB PORTRAIT FACES (2026-12-19, user: "attaque les portraits"; validated: "Portraits OK", committed). GB 2e:70c2 (the HUD, every other
     frame): C52F (hit) > 0: -1, face $b8, shaken (OAM x + 1) while C52F >= $58 and its bit 1 (4
     frames of 8, 64 frames); else ENDURANCE (C1C4 3) 1st: $a0; place C52B = C52C (racers: 8,
     ENDURANCE the ones left): $b8 (last); < 4: $a0; else $ac. TIME TRIAL: C52B 1 ($a0). C52F = $78
     at every explosion (0:0e71, 01:4488, 51fe; 0e75 itself not), the bomb stun (0:0e5a, each frame
     in its window), the player's bounces (bushes / posts 01:526c / 533d / 5385, a racer 01:5d95).
     PyBoy (ARCADE): last $b8 at the start, 7th $ac, hits 238 frames. Faces = tiles base + 2i
     (sprite i: row i / 3, column i % 3). tools/gbhud.py faces(): 3 faces per racer (C52B forced by a
     hook at 2e:70c2, 600 frames in the race), palette 5 sampled with each: same colours as the old
     portrait (= face $b8, unchanged), the rest of hud.json unchanged. 40_hud.py FACES (8 x 3 x 6
     tiles), SLIST without the portrait; hud.s face (FACEV SIG+22; HURT RVARS+170 = C52F x 2,
     counted down there, not while paused; the area x 14-39 rows 0-30 cleared); road.s HURT = $f0
     at boom, the stun, bushes / posts, the player's bounce (cleared before the line). Verified in
     Virtual Jaguar (GDB poll): ARCADE last -> face 2, 7th -> 1, hits -> 2 shaken every 4 frames
     to HURT $b0 then 2 to 0; TIME TRIAL face 0 (hit: 2). Not seen: ENDURANCE (its 1st / last
     rule), face 0 in a race (places 1-3). arcade_check (3 modes), pause_quit pass (ROM d8c43c92b77f).
     Then (user: "les portraits ne changent pas et lorsqu'ils vibrent, ils clignotent"): face cleared
     x 14-39 before drawing; hud runs in the VBlank chain after music.s and road.s, while the OP may
     already show the HUD's top lines: the blank area showed (a blink every 4 frames while shaken).
     Now the tiles are drawn over the old face, then only the column left over is cleared (x 14
     shaken, else 38). GDB: after a shake the bitmap is the still face's again (same hash). "Do not
     change": the GB's own faces of racer 0 (Slag Brothers' boulder): $a0 and $b8 nearly the same,
     only $ac differs (the others' 3 faces differ clearly); and last = the hit face (a hit while last
     only shakes), as the GB. VJ captures: TIME TRIAL face 0, start face 2, 7th face 1, all drawn.
     ROM c76aefa70ff1, arcade_check + champ + pause_quit pass.
   - ROCK / PYRAMID VANISHES ON CONTACT (2026-12-19, user: "Nevada: the rock in place of the W
     gives a bonus"). Not a bug: they played the Ant Hill Mob, and GB 01:51ed gives kind 2 (the
     rock / ball pyramid) as a W to GB racer id 5 only, everyone else explodes (road.s did the
     same; VJ check with Slag: the rock explodes). Real gap found and fixed: GB 01:51dd removes
     the object on contact BEFORE the racer / shield tests, so it vanishes for everyone, shield or
     not; road.s `hit` now blanks kind 2 (find + BLANK) before them (3 branches made long: out of
     range). Verified in Virtual Jaguar (CHAMPIONSHIP first race = slot 6, table 33, car held at
     GB x -48, GDB poll of the objects file): the rock at 2116 (type 98) -> BLANK 158 at the
     contact, crash 427 as before. Shield (GDB writes SHIELD 400 / SHKIND 11 each frame over
     entries 1900-2200): the rock -> BLANK at the contact, no crash, speed kept. arcade_check passes,
     ROM 7ac187720c03.
   - SMALL GB GAPS CLOSED (2026-12-20, user: "occupe-toi des petits manques par rapport au GB"),
     committed 2026-12-23. Four leftovers of earlier entries:
     (1) The rival's pursuit REST (GB 01:5c90-5d17, C51C / C51D): its 2-unit steering to the
     player's line (bump) now runs 40 frames (RCN, VARS+174), then rests RCD (VARS+172) = the shot
     cooldown by difficulty ($4000 PRO / $1000 KAMIKAZE / $ffff BABY: ecdv), - RATE[its GB id] a frame
     (01:6289 = 01:6279's values; no / 2 here); RCN cleared while resting, kept otherwise (not on a new
     rival, not while shoved: GB the same); with the player's GB id 3 only GB id 0 pursues (01:5cc6);
     skipped while FREEZE (01:5b6e). PyBoy (scratch c51d.py): C51D = C51A = $4000 at the start (PRO),
     so RCD = ECD there. VJ (scratch restlog.py, ARCADE B held): RCN counts across 3 rivals' approaches,
     40 -> RCD $4000 down $38 a frame (GB id 5).
     (2) The car TILTED while it bounces off a rival (GB 01:4612 / 4645: sprite entry byte 0 / 1 of the
     01:62f6 step instead of the normal $d0 / $d2: $d4 / $d6 on steps 1-6). gbcar.py bounce() forces
     C526 / C527 in PyBoy -> b1.png ($01) / b2.png ($81): one image per side. Side: PyBoy C1E6 + =
     right; $81 pushes left (C1E6 87 -> 53), so road.s PB 1 (XLAT up = left) = $81 = b2. 10_cars.py: b
     frames in the cart, poses + BLISTS (14 x b2, then 14 x b1) per car; carpal stores the player's
     LISTS / BLISTS in PLV, new entry CODE + 12 pbpose (d0 = 0 / 1 / -1) writes racer 0's GPU groups 0
     and 1; road.s bump calls it every frame (PBPOSE, 50_road.py). VJ (--cheat PB / PBI forced): both
     tilts drawn with the car's colours.
     (3) Engine pitch + the turbo bonus (GB 01:4063: C334 = (C1D1 + C1D3) / 4): music.s engine adds BV
     (moved to ram.inc). Then ENGINE ON THE GB SPEED (user: "le son du moteur est bizarre"): the GB
     (PyBoy, scratch gbeng.py, hook 20:4cc4) reaches its max 472 (racer 0 = GB id 1) in ~100 frames,
     f = C334 x 8 + jitter 944-1071; Burnout's speed needed ~10 s to reach that and went on to 549, so
     the pitch climbed for 15 s and ended ~3 semitones higher. Now road.s engsp simulates GB C1D3 in
     ESPD (ram.inc, VARS+176): ENGT = per-GB-id max flat / brake x3 / accel x3 from 01:4731 (50_road.py),
     B accelerates (or JT), C brakes, else coast -1; fixed -4 race over / bouncing, -8 exploding,
     river -8 above $80, bridge -2 above $140 (ESURF set by surf); 0 while Burnout's SPEED is 0. Called
     every frame, before the line too (.home: the grid is ~200 frames behind it; keeps d1). music.s
     uses ESPD + BV. VJ (scratch jeng2.py): +5 a frame from the start, 472 at ~140 frames, coast -1,
     brake ~-5. Brake / accel entry by surface (ESURF: road 0, river 1, ice 2, as GB C1E0 0 / 2 / 4).
     shortcut: the hills' max (01:4731 +2 / +4) is not simulated (flat max).
     Then (user: "fais baisser le son quand la voiture ralentit"): ESPD capped at max x SPEED / SREF
     (road.s VARS+180: Burnout's top speed reached since the line, ratchets up; cleared in .home, so
     the start keeps the GB's fast climb). Walls, off-road, coasting lower the pitch with the car, it
     rises back at Burnout's pace. VJ (scratch jeng4.py, "b:500,b+left:700,b:500,:300"): hit at ttf
     1145, SPEED 3792 -> 272, ESPD 472 -> 35, back up with the car; B released: ESPD 369 -> 0 with
     SPEED. ROM 0da7f7630136, arcade_check / champ / race2 pass.
     Then ENGINE UNDER THE EFFECTS (user: the engine with the roulette's sound; NOT the GB, whose
     effects take channel 3 from the engine, C264 bit 0): music.s plays the engine on DSP voice 4
     (free: the mixer does voices 0-9, the GB channels are 0-3) with channel 3's CHT, every race
     frame; voice 2 (channel 3) = the effects only (its tune part stays unheard, as before); the
     voice code is now the subroutine voice; pause mutes voice 4 too; dspfix.s checks voices 0-4.
     VJ (scratch jv4.py, "b:3000"): roulette ROUL 6-114, voice 2 the effect, voice 4 the engine
     (full volume, step moving), voice 2 silent after. ROM 4441b1f61ffc, arcade_check / champ /
     race2 / pause_quit pass. Then limited to the roulette (user: "limite le moteur continu à la
     roulette uniquement"): music.s FXID (MV+49, .b) = the effect playing's GB id; voice 4 is
     silenced while an effect holds channel 3 (SCH entry 3 vol not $ff), unless FXID = $0e. VJ
     (jv4.py): $0e engine on with the effect; $0f (ready) holds channel 3 -> engine cut, as on
     the GB; 7 (contact) does not hold it -> engine on, as on the GB. ROM 8bbefe199e87,
     arcade_check / champ / race2 / pause_quit pass.
     (4) OPTIONS sign FALL: the GB's OPTIONS entry is the TIME OVER fall (gradient, Dastardly's car, the
     sign crushes it, song 1, effects 22 / 12) with the same timeline: gbmenus.py tover() records
     'opt' (title A, sprites off) and asserts it against fall.json for the 6 languages -> optL.png;
     30_menu.py fall(): FSIGNS = TIME OVER, RETRY, OPTIONS per language; gbmenu options: fall
     (2 x PLANGS + LANG) before its screen. VJ: fall frames as the GB's, then the menu works.
     Not ported (not a gap): the player's push stopping at Burnout's road edge (the GB car cannot leave
     the road either). Also fixed: build.py's "cartridge full" message gives the size asked and the
     largest hole. ROM d1910f8a68ba (1445 KB free), arcade_check / champ / race2 pass; with the
     engine on the GB speed: ROM f60c9b621e38 (1444 KB free), the 3 checks pass.
   - Not verified before: the
     GB "1ST" at the line and the wipe: done 2026-12-12 ("GB END OF RACE"); the last text line sits at the
     bottom edge of Virtual Jaguar's visible area (as every menu screen's last rows).
   - Shortcuts: no GB messages (TURBO...) nor sounds, no protection blinking,
     GB C1C4 = 2 mode (W = item 4 at once) ignored, all GB objects (the missile
     too) use the largest frame scaled by the OP (scale vs the GB not compared yet).
8. Music/sound: GB tunes -> Burnout's MOD-like player (samples = the 122 files of the cart table).
   - RACE MUSIC DONE (2026-12-04, user: "vas-y pour la musique GB"): not a MOD conversion (the GHX
     instruments are per-frame macros: arpeggios, duty / volume steps) but the GB APU replayed.
     GB side: the driver "GHX Sound Engine v0926" exists twice, bank $20 (race tunes, also the
     in-race jingles 4-7) and bank $21 (title / menus), same code, same RAM ($c200-$c33x); entry
     $4000 (A = song, C = 0), frame update $4003 (from 0:008f). Race song of GB location k (the
     scenes' $cade, PyBoy): [13,12,15,10,14,11,2,0,1]. tools/gbmusic.py: PyBoy from the title,
     0:008f hooked to map bank $20 and start the song, hooks on the driver's 64 `ldh ($ffXX),a`, its
     13 `set 7,(hl)` triggers, the wave load 20:4bfe and the order reload 20:42af (intro start,
     loop start, loop end); a small APU model (envelope 64 Hz, length 256 Hz) -> per frame and
     channel (vol, sel, f) -> build/gbmusic/songN.bin (mask byte + 3 bytes per changed channel: vol,
     sel << 11 | f; $ff = loop; intro + loop stored: the loop's first frames differ from the
     intro's) + waves.bin (every wave RAM heard: 13 with the menus'; sel of the wave channel). ~74 s, one PyBoy. PyBoy pitfall: hooks on two adjacent instructions
     (20:4c34 / 4c36) loop forever inside one tick (it ate GBs of RAM): the tool exits past 3000
     hook hits in one frame.
     Jaguar side (patches/60_music.py, src/music.s): Burnout's DSP mixer runs from Jerry timer 1
     (prescaler 7, divider $84 = 24991 Hz, set at DSP $f1bb0e; SCLK never written), 208 samples per
     pass, then its sequencer tick ($f1b062: countdown $f1bb70, rows from the song at $168ca6) ->
     patched to jump to $f1b09a (PCM stream $f1bb94, voice mixing): voices 0-9 ($f1bbb8, $80 each:
     +0 pointer, +4 end, +8 loop length, +$c step 16.16, +$10 fraction | byte shift (24 = the
     long's first byte), +$14 volume, +$18 pan; scaled by $208c) keep what the 68000 writes;
     Burnout's sounds = voices 10-17 ($f1c0b8, $24 each, via the command slots $f1bb84-$f1bb90).
     music.s runs first in the $c268 chain, then road.s (was the ISRs' jsr at $8b1e / $8f6e before
     2026-12-05: the road shook, see USER TEST FIXES 2026-12-05): reads one frame, writes
     voices 0-3 (step from a table per channel, volume VOL[vol], pan centre, sample of sel; a
     pointer outside its sample is set again: the DSP writes its pointer back after its pass);
     paused (`$c1ab0`): volumes 0, the stream waits. State MV = $48518 (20 bytes in the race
     module image: zero at each race). Samples in the cart, read by the DSP: duties (32-byte
     cycles), the wave, noise 15 / 7 bits; step < 4 (the mixer moves one long per output
     sample at most, $f1b204), data runs on for a loop length past the end (checked once per
     pass). Verified in Virtual Jaguar (GDB, arc.json): stream advancing, voices 0-3 on our
     samples with changing steps / volumes; arcade_check passes (ROM b02181a3afe0, 827 KB free).
     Shortcuts: mono (GB NR51 panning only as on/off), VSTEP $0c00 per GB volume step not
     tuned by ear, no in-race jingles (Burnout's title module still loads its race song,
     unused), no audio check (no WAV dump in Virtual Jaguar), DSP reads of the cart not
     tried on hardware, a duty change may play the previous sample for one 8 ms pass.
   - MENU MUSIC DONE (2026-12-04, user: "vas-y pour la musique des menus aussi"). GB: bank $21
     songs, started by 0:0078 (B = song; logged in PyBoy along the menus): 4 intro (from its
     start), 1 from the intro's sign arrival (GB frame 712+917 = gbmenu IFR 909) through the
     language sign, and OPTIONS; 0 title; 2 racer select and the course / challenge signs; 3 course
     card; 7 podium (after a race). tools/gbmusic.py MENU -> menuN.bin. Songs 4 and 3 never reload
     their order list: they end on a short loop (4 / 64 frames from frame 1047 / 430, found by
     period() in the channels' state), which the GB never reaches. The menu tunes sweep the wave
     RAM (a pulse of moving width): waves.bin holds every wave heard (13), the stream's sel picks
     one (CHT: 32 samples per channel, 260 bytes). The bank $21 copy of the driver has the same
     code (asserted at every hooked site); hooks are filtered by bank (the title's own tune runs
     the other copy).
     Jaguar: the title module runs another DSP program (a different player: $19160-$1afec at
     $f1b000, started at $f1ba6a; stops itself on $f1bbe0 = -1). music.s MENU 1 (60_music.py, a
     second assembly sharing the samples): menuin (title $846e's jmp, before gbmenu) stops it,
     copies the race module's patched DSP program (cart copy of $108a0-$120f8; its own init at
     $f1ba58 sets voices 0-9, the timer, the interrupts) and sets MUSV; gbmenu's ISR calls
     MUSV every VBlank; MSONG (gbmenu, per scene; -1 = silent: boot logos) picks the tune, MCUR
     restarts the stream when it changes (the same tune across scenes keeps playing). The music
     volume $208c = $2090 & $2044 every frame (the title's ISR computes it with its fade, and
     gbmenu replaces that ISR). menuout (title $a3a4, gbmenu's way to the race; the replaced
     move.l #$97dc,$209e.w done there) stops ours ($f1bb80 = -1), copies the title's back ($9ce6)
     and starts it ($f1ba6a), so the title's start-race path talks to its own DSP as before.
     RAM: MUSV $2124, MSONG $2128, MMV $21a0 (26 bytes) (src/ram.inc; $2100-$2123 = track 8).
     Verified in Virtual Jaguar (GDB, arc.json): silent logos, 1 on the language sign, 0 title, 2
     racer / challenge, 3 card, then the title's DSP program back and the race with its tune;
     intro 4 -> 1 (no buttons); arcade_check passes (ROM 64ca45dbabe5, 687 KB free).
     RETRY sign (2026-12-04, user: "vas-y pour la musique de l'ecran RETRY"): song 1, as the GB
     (PyBoy, gb_race.state braking to TIME OVER: jingle 5 at 5173, stopped at 5396 ($4006, white
     wipe), 0:0078 B = 1 at 5401 with the "TIME OVER RETRY?" sign); here gbmenu retry = ENDURANCE
     eliminated (song 1 too: logged at 6228 after the C52D poke, tover).
     ARCADE TIME OVER SIGN DONE (2026-12-04, user: "vas-y pour le panneau TIME OVER en ARCADE"):
     tools/gbmenus.py tover() boots the GB per language to TIME OVER and grabs the still sign 300
     frames after 0:0078 B = 1 (build/gbmenu/tover0-5.png, translated); 30_menu.py adds them as
     screens T_TOVER (after the sign-select ones); gbmenu .arc not qualified with RESULT $ff ->
     tover (MSONG 1, showw the sign, podwt: A = this course again, B = quit), else the podium.
     Verified in Virtual Jaguar (GDB, arc_idle.json, TLEFT poked to 1): RESULT $ff, MSONG 1, the
     sign shown (ROM c5136e49f835, 622 KB free). (Shown still then: the fall
     came later, SIGN FALL below.)
     ENDURANCE RETRY SIGN DONE (2026-12-04, user: "vas-y pour le panneau RETRY en ENDURANCE"):
     tover() also boots ENDURANCE (title Down, A x4) and pokes C52D = $fe (the GB's "eliminated")
     at 6000: the race ends, song 1, the "RETRY ? A=YES B=NO" sign (no TIME OVER line) ->
     build/gbmenu/retry0-5.png (translated: REESSAYER ?, WIEDERHOLEN?, OPNIEUW?, ...); 30_menu.py
     screens T_RETRY = T_TOVER + 6; gbmenu retry shows it (was the course's card), same answers.
     Verified in Virtual Jaguar (GDB, ENDURANCE recipe with B held 1800 frames, then EOUT $161e6a
     poked to 1 past the line: before it road.s clears VARS every frame): jingle 5, RESULT $ff,
     MSONG 1, the sign shown (ROM c65305095b72, 604 KB free). (Still then: SIGN FALL below.)
     SIGN FALL DONE (2026-12-04, user: "vas-y pour l'animation de chute du panneau RETRY"; both
     signs: the GB's TIME OVER fall is the same, asserted). GB (PyBoy, from the tune): the screen =
     a gradient (the window, colours per line), Dastardly's car (sprites, 2 frames) drives in from
     the right at 1 px / frame, after 78 frames the sign (BG, SCY = -WY) falls, accelerating (its
     bottom on line WY 0 -> 144 in 61 frames), lands on the car (x 40) and crushes it (3rd sprite
     set); the sign's own gradient columns take the screen line's colours. tools/gbmenus.py tover:
     per sign a run with the sprites off (LCDC bit 1 cleared each frame) -> toverL / retryL.png
     (landed, no car); retry 0 also with them -> fall_bg.png, fall_car0-2.png (A - B pixels,
     origin = the leftmost sprite of the previous frame's OAM), fall.json (139 frames: wy, car, x);
     asserted on every frame of the 13 runs (gradient + sign where not gradient on lines < wy +
     car over all). 30_menu.py fall: screen T_FALL (the gradient; palette of all), FSIGNS (12
     blobs, 0 = gradient), FCARS (blob, phrases, rows, YPOS), FALLTAB. gbmenu fall: unpacks the
     sign to FSIGN $100000 and the cars to FCAR $106000 (+$1000 each), shows T_FALL, then per
     frame RAW objects (RSON): the sign's lines 144 - wy.. at line 0 (transparent), the car
     (transparent, XTAB x: off the right edge = off the 352-px display); A / B read once landed;
     tover / retry clear RSON. Verified in Virtual Jaguar (ENDURANCE, EOUT poked at $4.l =
     8400325: deterministic to 2 frames): mid-fall frame = the GB's, landed sign + crushed car, A
     -> the race again, B -> the title, no object left; ARCADE TIME OVER the same; arcade_check
     passes (ROM 78538de838b9, 607 KB free). Input during the fall ignored (not checked on the GB).
     WIPE DONE (2026-12-04, user: "vas-y pour le volet blanc avant le panneau"). GB (PyBoy, from
     the race's loss, with jingle 5): a window of a 2-colour pattern (32 px periodic, anchored at
     its left edge) slides in from the right 1 px / frame (WX 165 -> 7, 158 frames), both colours
     +8 per component every 2 frames up to white, white (LCD off) until the gradient: 228 frames.
     tools/gbmenus.py wipe (retry 0, 240 frames kept before the tune) -> wipe.png + wipe.json (per
     frame: left edge, light, dark; asserted: the pattern from the edge on every frame). ram.inc
     TOUT (moved from road.s) and WIPEN 228 (40_hud asserts it): road.s leaves the race at TOUT =
     WIPEN (was 120). 40_hud.py wipe: WBIT (1 bpp 192x144, 3 phrases: past the GB screen's right =
     past the display), WIPET (XPOS, dark, light), WOT / OBJ3 (the HUD object linked to WOBJ
     $163f00, bitmap in race RAM (ramcode)), WOF (full cover: the wipe alone). CLUT: the HUD
     moved to 242-255 (8 shared + 4 portrait max + 2 icon), 240 / 241 = the wipe's (1 bpp INDEX
     120; hud.s update writes from 242). hud.s: lost (TOUT, or RESULT $ff once road.s cleared TOUT
     as the race is left) -> wipe before update: slide = OBJ3 in SRC + WOBJ + CLUT 240/241; full
     cover = WOF alone in SRC (the GPU copies it every frame, also once hud stops running while
     the race is left) with CLUT 254/255 (leaving the race blacks the low entries, 240 included;
     the HUD's are kept) and no update (the HUD hidden). Pitfall found: SRC must never hold the
     HUD alone while lost, the GPU copies it at any time (it caught the HUD between two writes).
     Verified in Virtual Jaguar (ENDURANCE, EOUT poke at $4.l 8400325): slide over the race with
     the HUD intact, fade, white until the race is gone; ARCADE TIME OVER to its sign;
     arcade_check passes (ROM 9daf85067d6e, 602 KB free).
     Shortcuts: the GB restarts song 2
     on the course select, here it plays on; songs 5 and 6 (not reached in the logged menus) not
     converted.
   - WHITE GAP DONE (2026-12-04, user: "vas-y pour l'écran blanc au lieu du noir", then "la
     colonne de 1 px au bord gauche", "les 4 lignes noires en bas pendant le volet"). Between the
     wipe and the gradient (VJ, ENDURANCE, EOUT poke at $4.l 8400325): the race's exit
     ($8716-$8750) sets $c1b1c, waits for Burnout's fade ($b246 $200 -> 0, $20 per frame, $4.l
     ≈8400560-8400577), then writes BG 0 4 times between VBlanks; meanwhile the race ISR $8b10 keeps
     showing its last OP list, no longer rebuilt: the OP consumes the wipe object in it and the race
     (its CLUT blacked) shows below. Then the boot ISR $99455e (OP list = one STOP at $130668: only BG
     $f00058 shows) while the title module loads (to $4.l ≈8400672), title ISR $9044 6 frames, gbmenu.
     Done (40_hud.py, hud.s): the wait `tst.w $b246 / bne.s` at $8722 -> jsr wt (hud.s +8): a lost
     race, every VBlank a fresh WOF in WOBJ+32 / +64 by turns and the ISR's OLP source $c18ee on it
     (the ISR writes OLP at its start; $4.l is incremented late in it, so writing OLP directly came
     after the display start: a black band; WOBJ itself is rewritten with WOT by hud's wipe, still
     run); the 4 `move.w #0,$f00058` -> jsr bgx (hud.s +12): BG white if lost (`lost`), else 0; BG
     stays white through the boot ISR; gbmenu fall clears BG after show (menus' borders black). WOF
     (full cover) at x 0 (was XPOS 1: the display's x 0 showed the race) and the wipe bitmap 147 rows
     (WH; rows past the GB's 144 repeat its last: the display's bottom lines showed the race).
     Pitfalls: BG writes during the race are overwritten (the GPU writes it per line); VJ frame numbers
     drift with several VJs at once: log $4.l (scratch jisr2.py). VJ: white from the full cover to
     the gradient ($4.l 8400560-8400593 sampled), the fall with black borders; arcade_check passes
     (ROM 3f16e8b002c2). The build.py boot patch (white BG after the race's jsr) is gone: bgx does it.
   - CHECKS + HORIZON LINE + BUZZ DONE (2026-12-04, user: "vas-y pour vérifier A, B et le TIME OVER
     en ARCADE + ... une fine zone bleue entre la route et le background ... un bug sonore ... un
     grésillement désagréable"). VJ: ENDURANCE RETRY A (pressed after the fall: a press during it
     is not taken, waitpad) -> the race again (race ISR $8b10, HUD, no leftover); B -> title;
     ARCADE TIME OVER -> its sign. Blue line: 1-2 lines between the horizon (150 rows, lines 18-167,
     all shown) and the road's first line show the BG, from the sky's BG table (track entry +60) =
     the GB sky's top colour ($0bcd on the ENDURANCE course: dark blue); not from the wipe work
     (already in a 16:20 capture). Tried: horizon 1 line lower (sub.l #H-1: the gap moved with
     it), height +1 at $d0b0 (2 lines: reads past the data), a data row more (not shown). Done
     (20_tracks.py): that table = the course's main ground colour (ground(k)): the gap reads as
     one more ground band. Checked on the 9 courses (TIME TRIAL, Left x (9 - k) on the course sign;
     a diagnostic ROM with that BG magenta: the gap = 2 lines on each (3 on course 2: 149-151), at
     rows 111-163; previews with the ground colour blend on all 9). Hills (2026-12-04: same ROM, frames 2600-4600
     every 400 on the 9, 54 captures): 1-3 lines in 53; 7 lines once (course 5 at 2600, a crest: the
     road starts lower), filled with the ground colour it reads as one more green band. No change. GB at the same kind of
     crest (PyBoy, course 5 scene $51, A held, SCY $2a - 18): no band, the panorama's white bottom
     goes down to the road and the ground starts on the road's first line. Matching it = BG = the
     panorama's bottom colour, but that left a visible line on flat road (tried earlier): kept. Other
     courses (scratch gbcrest.py: TT scene $42 + 3K from gb_race.state, A held, captures at SCY
     $2a - 18; 1 2 3 7 8 + 0 from a first pass; 4: no hill in 3000 frames; 0 and 6 hang PyBoy
     later): the same, the panorama's own art (likely its rows below the flat cut: not checked) goes down to the
     ground's first stripes, on the road's first line. To match: a taller panorama (GB rows past
     93, captured at a crest) under the road; not done (wrong guess: see HILL CRESTS below). ARCADE's grey-blue band at the horizon is the GB panorama's own bottom
     (pan0: (128,128,176)), as at 12:17. Buzz: measured (scratch jvoice3.py, GDB reads of voices
     0-3 during a race): pointers off their sample for up to ~28 frames (other samples' bytes
     played): music.s sets the pointer on a sample change, the mixer writes each voice's pointer
     back at its pass end (load at $f1b138, store at $f1b2a6) and undid it whenever the 68000 wrote
     during the pass; DSP passes (120.15 / s) and VBlanks drift slowly, so it came in runs ("de
     temps en temps"). Done: src/dspfix.s (DSP, in the skipped sequencer $f1b406-$f1b6ee, only
     reached from $f1b06c; jump from $f1b128 replacing its two movei): at each pass start, voices
     0-3 with a loop whose pointer is not in [end - loop, end + loop) restart at end - loop (shift
     24). After: only isolated reads off sample (between a write and the next pass start, fixed
     before mixing), no runs; arcade_check passes (ROM 0cf446716112). Not heard (no WAV dump in
     VJ); the music.s check stays (harmless).
   - HILL CRESTS: PANORAMA DOWN TO THE ROAD DONE (2026-12-04, user: "vas-y pour allonger le
     panorama sous la route"). Found first: the GB has no extra rows there, its whole panorama
     comes down with the road (course 8's village ~15 lines lower at SCY $2a - 18, more sky on
     top). Jaguar: $6e4d2 (247), $c1aa0 = $c1aa4 = [$f03ff8] (79) and the OP list (horizon y 38,
     road SCBM y 338) stay constant on hills; the gap is the race ISR's sky phase (r19 = $f6 -
     [$f03ff8] = 167 lines of the BG table +60, then the line records): it always ends on the
     road, so the line just above the road always reads entry 166 (diagnostic ROM with entry
     numbers as RGB colours, bit 0 = 1: VMODE is mixed, an even word is CRY): flat = entries
     165-166, course 5's crest at 2600 = 160-166 (the ISR starts lower). Done (20_tracks.py
     SKYL 167, SKYG 3): entries 164-166 = the ground's main colour (flat look unchanged), entries
     below = the horizon's rows' main colours upwards from its bottom row (entry 163 = row H-1).
     Verified in Virtual Jaguar: course 5 crest white down to the road (GB: the same), flat
     unchanged; courses 1 and 8 at 2400-4500 every 300 (no crest caught): no artefact.
     arcade_check and champ pass (ROM 12f538b897c5, 598 KB free). Limit: one colour per line (rows' main colour), the horizon
     object itself does not move (its bottom rows show twice at big crests).
     Not found: what starts the ISR's sky phase lower at a crest (no 68000 / GPU variable seen
     moving: GDB polls of the above every ~30 frames). Partly found 2026-12-05: music.s's varying
     time before the GPU restart (see USER TEST FIXES 2026-12-05). Moving the horizon with the road (the GB's
     way) needs that line per frame. Diagnostic ROM recipe: in 20_tracks.py set new[60] to
     word i = (i & 31) << 11 | (i >> 5 & 31) << 1 | 1, build, copy build/wacky.j64 aside,
     restore the file and rebuild (build.py also overwrites ../output).
   - USER TEST FIXES 2026-12-05 (user: "il manque toujours la transition entre la sélection de
     la course et la course, la route vibre avant que l'on accélère, il y a toujours des sons
     parasite lors de la course, l'animation de la sélection de la course n'est pas très fluide
     et sur BigPEmu ... on passe d'un écran noir à un écran violet").
     - Road shaking at rest: music.s ran in the ISRs' jsr at $8b1e / $8f6e, before their GPU
       restart ($8b3c / $8f8c); its varying time moved the line the GPU raster ISR starts
       counting from (the road shook by a line, the crest gap grew). Now first in the $c268
       chain (60_music.py: $c26a -> music.s, which ends `jmp` road.s; the jsr stays mdraw).
       Verified in Virtual Jaguar: idle frames 2800-2807 identical, course 5's crest gap at 2600
       7 -> 4 lines.
     - Burnout's own sounds off (user: both the Burnout sounds and a "grésillement"): DSP voices
       10-17 (engines $e0b2, skids, crashes) are scaled by $2088 (mixer $f1b14c: voice pairs
       r27 < 4), set by the race at $b1a0 from option $2042 x fade; its one non-constant write
       $b1d2 `move.l d0,$2088.w` -> `clr.l $2088.w` (60_music.py; every other write is #0).
       GDB: $2088 = 0 through the race ($ffff in the menus). The rest of the "grésillement" is
       not heard (no audio dump); the mixer cannot wrap (4 GB voices at full ~ +-10000).
     - GB start wipe (gbmenu `go`, hud.s, 40_hud.py wipe()): GB (PyBoy, gbtrans path, frames
       4611-4851): the card goes white (19 frames), then the end wipe's pattern (wipe.png, phase
       0 at its left edge) fades in from white at full cover (each channel min(248, final + 8 x
       steps left), a step per 2 frames: 62 frames, final light (248,176,104), dark
       (152,80,32)), then its left edge moves right 1 GB px per frame (158 frames, the race and
       HUD revealed on the left), then the countdown. Jaguar: `go` sets BG white (shown while the
       race module loads, ~3 s in VJ) and hud.s STW ($161e1e, SIG+30) = 0; hud's wipe plays
       WIPES (STW < NST = 220) from the race's first hud frame, the end wipe (WIPET) otherwise;
       cdstart waits for STW >= NST before the countdown. Verified in Virtual Jaguar: card,
       white, pattern, slide, countdown 3 (ARCADE), TIME TRIAL starts; arcade_check and champ
       pass. UPDATED 2026-12-06 (item 7 "CARD -> START WIPE" / "BLACK FRAMES FIXED"): the GB card
       FADES OUT to white first (60 frames, gbmenu fadew; the "19 frames" above = its LCD off),
       the load is now ~0.5 s, WIPES starts at its fade frame 11 (NST = 51 + 158 = 209), and the
       race's first GPU lists are hidden behind the STOP list (hud.s olp).
     - Sign select (challenge / TIME TRIAL): VJ keeps one STRF step per frame (GDB: FRAMES vs
       STRF, no frame dropped by the crops' unpack); the jerkiness is the GB's own motion, 4 px
       every 2nd frame = 9 px jumps at 30 Hz once scaled x2.19. 30_menu.py: a held frame gets its
       neighbours' midpoint (the old sign always; the new one only when Muttley's crop moves the
       same, else GB-exact so the rope stays on the sign).
     - BigPEmu (NOT fixed): reproduced with a scratch copy of D:\RetroBat\emulators\bigpemu
       (`BigPEmu.exe ROM -localdata`, keys sent by keybd_event: D = A, S = B, Q = C, A key =
       Pause, Z = Option; window screenshots): menus and card fine, then a plain purple screen
       (86,0,133) for good (VJ: black while loading, now white). Retail BigPEmu cannot compile
       scripts (the developer build can); EEPROM saves per ROM hash in its userdata. Leads (not
       tested): menuout waits for the DSP to stop itself (`btst #0,$f1a114`), the race waits for
       the DSP to take a sound command (`tst.l $f1bb88 / bne` at $e074); a crashed GPU/DSP would
       hang there. Bisect: scratch bbuild.py OUT SKIP (build.py without the patches whose names
       start with SKIP, comma separated): 60_ (music), 50_,60_ (road), all but 30_ (GB menus +
       Burnout's race). Driving BigPEmu takes the user's screen and keyboard: the user chose to
       do it later.
     ROM 0526e5dd1774 (597 KB free).
   - BIGPEMU: UNINITIALISED RAM (2026-12-05, user: "vas-y pour tester BigPEmu maintenant").
     BigPEmu (retail) again: card, white BG while loading (go's), then a dark purple (24,0,60)
     screen for good. The bisect ROMs never boot there (no 60_music: gbmenu's ISR calls MUSV,
     never set: zero in Virtual Jaguar, garbage in BigPEmu) -> BigPEmu's RAM does not start at
     zero. Reproduced in Virtual Jaguar: GDB monitor `halt 68k` at boot, fill a range with $a5,
     `c` (scratch jfill3.py PORT BYTE A0:A1; the stop reply comes async, poll `?`; some ports
     never connect, e.g. 9841 / 9941): $168c00-$1f0000 or $1ac600-$1ce400 = menus fine, the race
     never starts (watchdog: a blit with count $FFFFFFFF at its start, GPU PC escaped);
     $160000-$168c00, $100000-$168c00 + $2100-$21ff: race fine. Pieces of $1ac600-$1ce400
     filled alone ($2200 bytes each) all ran: the culprit reads were not pinned down. VJ at
     gbmenu FRAMES 112: $1a0000-$1c20cf all zero (never loaded; the boot module's samples start
     at $1c20cc). First fix in gbmenu `boot` (cold start): WRONG, VJ hung at frame 214 (a blit
     with garbage, GPU PC in main RAM): that RAM is in use at boot (zero again by FRAMES 112).
     Fix (shortcut): gbmenu `go` clears $1a0000-$1c20cc just before the race loads. ROM
     96ecd9dc38d3: arcade_check and champ pass (a first champ run lost its GDB connection: a
     stray Virtual Jaguar left by the GDB experiments; kill them before the checks). Not yet seen in BigPEmu: driving it failed (focus refused,
     SetForegroundWindow / Alt trick; the isolated copy needs HDROutput 0 + DisplayMode 1 or
     its D3D12 window captures black; a graceful close rewrites its config: restore it). The
     driver now sends no key unless BigPEmu is in front (earlier runs could type D / S into the
     foreground window). Other never-written RAM read by the race would show the same way.
   - BURNOUT SPEECH OFF (2026-12-05, user: "un bruit de test (note stridente qui change souvent)"
     in the race, and Super Burnout's "best time" still heard at the race's end). Burnout's speech
     is the DSP's PCM stream `$f1bb94` (command -2, volume `$2084`, not `$2088`): the engines'
     frame list ($e0e8-$e104, when the stream is idle) appends sample 5 ($c1ab7), 3 / 4 (player
     +$70 bits 0 / 2 = best lap / lap record, set at a lap's end $c2d0 / $c2f0) or the laps-left
     speech ($e306, once a lap). VJ (scratch jend.py, warp before the line): at RESULT the stream
     plays $1ced48-$1d3c50 (~1.7 s) at $2084 = $ffff. Fix (60_music.py): $b1e2 `move.l
     d0,$2084.w` -> `clr.l $2084.w`. Verified in Virtual Jaguar: $2084 = 0 through the race and
     the line (the stream still runs, muted); arcade_check and champ pass (ROM fef997e4c054).
     The shrill note (user: "tout le temps pendant la course, dans Virtual Jaguar, 3 notes qui se
     répètent", also with the 3 2 1): VJ (scratch jsil.py: race RAM code patched so $208c = 0
     too): the DSP's output buffers ($f1c1d8-$f1c858) are all 0 in the race, so with $2088 / $2084
     at 0 only the GB tune (voices 0-3) is left. Every race tune and jingles 3 / 5 / 9 play 3 high
     notes on GB channel 3 (wave: f 1871 / 1992 / 1812, ~1/3 of the frames each). The real GB race
     (PyBoy, scratch gbsfx.py, APU writes from gb_race.state, A held, 1800 frames): channels 1, 2
     and 4 = song 13, channel 3 never plays those notes (silent, then the sound effects' 959 /
     987 / 1023 / 1051 and low f: the driver's effects, 20:4de1 via 0:00c3, hold it);
     gb_prefinish.state (finish, jingle 9) 1500 frames: channel 3 silent. Fix (music.s, MENU 0):
     voice 2 (GB channel 3) always off in the race; the menus keep it. Verified in Virtual
     Jaguar (scratch jv2.py): voice 2 volume 0 over 60 s of race from the countdown; arcade_check
     and champ pass (ROM 0a98c71f3930; one champ run and two probe runs first lost their GDB
     connection: VJ's --frames ran out).
   - GB ENGINE SOUND (2026-12-05, user: "ajoute les bruitages GB de la course (moteur)"). GB
     (PyBoy, scratch gbeng*.py, APU writes + RAM per frame from gb_race.state, also restarted as
     tools/gbcount.py): the driver's effect on channel 3 while C264 bit 0 (20:4c43, every frame):
     f = C334 x 8 + (C32F & $7f), C32F = (C32F + $18) ^ $4c (a jitter); C334 = (C1D1 + speed
     C1D3) / 4 (01:4063; C1D1 stayed 0); wave ffffffffff0000000000000000f8800f (20:4c02), level
     100 %. It starts 5 frames before the countdown's "3" (frame 742; idle: C334 0, a low
     rumble), is silent at the finish (gb_prefinish). Port (music.s engine, MENU 0): voice 2
     (GB channel 3) = the engine instead of the tunes' part, C334 = SPEED x 10 / (4 x SPK) & $ff,
     jitter EJ (RMV+48, the state is now 50 bytes), wave ENGINE (60_music.py, appended to
     waves.bin's: sel ESEL = 13), VOL[15]; on while CDF != $7fff (hud's countdown started) and
     RESULT = 0; paused: all voices off as before. CDF, RESULT and SPK moved to ram.inc (music.s
     reads them). rmac pitfall: `15<<16|ESEL<<11` evaluates left to right (volume came out 0):
     parenthesised. Verified in Virtual Jaguar (scratch jeng.py): volume 46080 from countdown
     frame 11, step 2685-2772 at rest (jitter), ~5400 at speed 3385 (= GB f ~1040, 65 Hz), 0
     after RESULT; arcade_check and champ pass (ROM a377697caa9b).
     Not done: 2 players (C1D1: done 2026-12-20, SMALL GB GAPS CLOSED). Not heard (no audio dump). Engine wave per racer: see GB RACE
     EFFECTS.
   - GB RACE EFFECTS (2026-12-05, user: "ajoute aussi les autres bruitages GB de la course").
     GB: effects start with 0:00c3 (B = id -> 20:4015 -> 4de1); definition 20:7d6e, 5 bytes: the
     sequence of channels 1-4 (byte 0 bit 7: the background, kept in C337: the engines 2-4, channel
     3), byte 4 a priority. Every call (ROM scan of `cd c3 00`, 27): countdown 01:40cf (0 at "3" "2"
     "1", 1 at the start; PyBoy: GB frames 774 836 898 960, 27 after each digit; engine 01:40c8 at
     742 = table 01:4681[C1C3]: 2 / 3 / 4, same pitch, 3 waves), 7 bushes / bridge posts
     (01:5271 / 5342 / 538a) and racer bumps (5d9a / 5da4), 9 every 16 frames while C525 (stun
     $70, from the opponents' shots 0:0e53), $0a ramp jump (53e4), $0b turbo items 2-4 (54a7 /
     54e7; item 1 none), $0c explosion (0:0ea6: pyramid, parked vehicle) and projectile hits
     (01:6206 / 6270, 5bd8), $0d / $13 (opponents' shots), $0e roulette start (51c1), $0f its end
     (5416) and TIME TRIAL's W (51ae), $10 / $11 projectiles 5-7 / 8-10 (5554 .. 55ab), $12 freeze
     thunder (01:4555: when C1FB, $78 down, is 116 108 96 84 76 64 52 44 32 24 16 4).
     tools/gbmusic.py log_sfx: two PyBoy runs from the title (song 13 under it), with the effect
     started at frame 2 (20:4015) and without (that update skipped: 20:4de0 ret); a channel of
     its definition is held until 16 frames equal the run without it (channel 3: silent, its
     race background being the engine); rows (255, 0, 0) = not held -> sfxN.bin (enc: 14-597
     frames), engines.bin (wave per GB racer id), their waves in waves.bin (19; the tunes only
     renumbered: decoded the same). Port: SFXQ (RMV+50, $100 + id; RMV now 52 bytes) asked by
     road.s (bushes / posts 7, boom $0c, ramp $0a, W $0e / TIME TRIAL $0f, roulette ready $0f,
     turbo 2-4 $0b, projectiles $10 / $11, missile hit $0c, freeze THUNDER $12) and music.s
     (CDF 27 89 151: 0, 213: 1); music.s plays it (SFXV = RVARS+96: SPTR + SCH, cleared at the
     race's first frame): its held channels replace the tune's (and the engine on channel 3);
     the frame reader is shared (rdfr). Shortcuts: a new effect replaces the one playing (the
     GB keeps per channel priorities); not played: 9, $0d, $13 (no opponents' shots in the
     port), racer bumps (Burnout's collisions). rmac: two short branches out of range after
     the inserts (road.s bls / beq). Verified in Virtual Jaguar (scratch jsfx2.py, jsfx3.py):
     the countdown's 0 0 0 1 at CDF 27 89 151 213, $0e at the W, $0f ~2 s later; every effect
     forced through SFXQ starts and ends at its length (18-72 frames; $0e runs on until
     replaced); arcade_check and champ pass (ROM f61cf4a8283a). Not heard (no audio dump).
   - GB BUMPS AND HITS (2026-12-05, user: "ajoute aussi les bruitages des tirs adverses et des
     chocs"). GB: the opponents DO shoot: 01:5c70.. (not in TIME TRIAL, mode C1C4 = 2) arms C522 =
     +-1 at random with effect $0d, the shot C523 / C524 closes in; at the player (0:0e20, lateral
     < $30): C522 > 0 = stun (C525 = $70, effect 9 every 16 frames; not for C1C3 = 4 or under a
     shield), < 0 = explosion 0:0e75 ($0c); stunned + racer contact = the explosion too (01:4480).
     The player's projectile hit (01:5bbe): C518 = $01 -> $0c, $81 (kind $ff) -> $13. Racer bump
     (01:5d18, the player against the rival C517): effect 7. Port: road.s at `.out` (each frame,
     after hit / items / surf): the player's CRASH rising (LCR = VARS+82, CRASH at the last frame)
     with no effect asked this frame (ours: boom / lava ask $0c first; $d4b6 sets +$6e at once)
     -> SFXQ $107: Burnout's racer collisions (removed 2026-12-09: GB CONTACTS); missile hit -> $10c / $113 by MK; SFX + 19
     (gbmusic.py / 60_music.py; sfx19 18 frames, waves unchanged). Opponents' shots: see
     OPPONENTS' SHOTS.
     Verified in Virtual Jaguar (scratch jhit.py): a forced player crash (+$6e = $e1) plays the
     $107 stream, a forced kind-1 missile on the nearest opponent crashes it and plays $113;
     arcade_check and champ pass (ROM b01448c0e1ea). Not heard (no audio dump).
   - OPPONENTS' SHOTS (2026-12-05, user: "ajoute aussi les tirs adverses comme sur GB"). GB (PyBoy
     log scratch gbshot.py, Arkansas): the rival = the racer just ahead (C516 = its GB id from
     C50F, FF8A = $78 - its gap in steps). Cooldown C51A -= 01:6279[C516] per frame (words $80
     $18 $30 $10 $40 $38 $28 $20, / 2 for C1C3 = 3; not while C1FB freeze: 01:5b6a returns);
     at 0 and the rival in view (FF8A $08-$47, i.e. 48-112 steps ahead), not hit (C51F), no shot
     out (C522), race on (C52D): it steers 1 GB unit per frame to the player's line, C519 + 1;
     at $30 (48 frames; reset when out of view) not in TIME TRIAL (C1C4 = 2): C51A = $ffff BABY /
     $4000 PRO / $1000 KAMIKAZE (C1C6), C522 = +-1 at random (C1E6 + FF9E), C523 = FF8A, C524 =
     the rival's x, effect $0d. The shot lies on the road: C523 += C1DB (the player's steps),
     gone at $78; contact (0:0e20) at C523 >= $70 and |x - C524| < $18, not in a jump (C534) or
     C526: +1 bomb (31:5764 -> 1b:7131) = C525 $70 (01:4116: effect 9 every 16 frames, pad
     Left / Right forced by bit 5 = 32 frames; nothing for C1C3 = 4 or under C1F3 / C1F4), -1
     oil slick (31:5785 -> 1b:70d5) = explosion 0:0e75 (C1F4: just gone). Also: stunned + off
     the road = explosion (01:4480), C52F $78 = the portrait's hurt face (bank $2e 70c2):
     ported 2026-12-19 ("GB PORTRAIT FACES"). Variant images 31:57a6 / 57c7 when FF97
     = 1 / $ff (course scenes: Michigan / New York; other modes' values disagree): NOT used.
     PORT (road.s eshot, after items; ESK ESP EX EAIM ECD STUN = VARS+84..+92, +116, cleared /
     ECD set (ecd) before the line): the rival = the nearest of racers 1-6 ahead; window 48-112
     GB steps (GSTEP 27 units = 20_tracks STEP 0.85 entries); not in TIME TRIAL ($2152 = 0),
     FREEZE, RESULT; ESP = the rival's +$24, EX = its +$28 moved up to 48 GB units toward the
     player's (shortcut: the rival car does not steer); contact = ESP - DIST in [0, 8 steps)
     and 24 GB units, not CRASH / JT / SHIELD; bomb: STUN = $70 (not GB id 4), slick: boom
     ($0c + Burnout crash). Stun: surf `.lat` replaces Burnout's lateral move by +-STV (640 =
     measured full steering at speed, ~39 GB units per 32 frames as the GB's) before the grip
     code. Drawn by the missile entry (mdraw) while no missile flies (shortcut: one at a time,
     the player's first), at ESP + CAR; MISST 4 types per course (20_tracks MISS + the 2
     shots), MXOFF now a table per kind (road.json mxoff list: 80 80 40 80). SFX + 9, 13.
     Verified in Virtual Jaguar (scratch jshot.py, jshotpic.py; ARCADE Arkansas, PRO): natural
     shots (a slick at TTF 403 with $0d, met at 429: crash + $0c; a bomb at 695, missed),
     cooldown -$80 per frame behind GB id 0; a forced bomb: STUN 112 -> 0, effect 9 every 16,
     the car swerves; a forced slick: crash; screenshots: bomb and slick drawn on the road
     ahead; arcade_check and champ pass (ROM 5cbaeabf6c72). Not heard (no audio dump).
     FIX 2026-12-06 (user, played on the GB: the oil slick makes the car slide, the bomb stops
     it; the port had them swapped): the effects by sign were right, the IMAGES were swapped:
     ESK 1 (stun) = oil slick 1b:70d5, ESK -1 (explosion) = bomb 1b:7131 (20_tracks MISS kinds
     2 / 3 exchanged, mxoff follows: 80 80 80 40). arcade_check passes (ROM c6544a2ddc12).
   - CARD -> START WIPE (2026-12-06, user: on the GB the card's jingle ends and the wrench
     screen comes at once; here the jingle was cut and a white screen came first). gbmenu `card`
     waits for the jingle's end (menu3.bin: 430 frames from MSONG 3, then its tail loop; a button
     still skips) instead of 120 frames. The white (go's BG, ~2.3 s card -> wipe, GDB PC samples,
     scratch pcs.py) was: Burnout's title fade-out wait `$a428 moveq #$28,d0 / trap #3` (40
     frames) -> 1; its race song + samples load / delta decode `$a472 bsr $9e3a` (~0.75 s,
     useless: sequencer skipped) -> nops (60_music.py); the race module's unpack -> the module
     stored RAW (build.py, always; 168 KB free left). Now ~0.85 s: race init + our roadcol setup
     ($bc75xx in the cart, ~0.4 s: $6ef60 rows recoloured byte by byte, GROUND). User asked to
     unpack during the card instead: impossible as is (the race module loads at $8000 over the
     title module that shows the card), raw storage removes the unpack. Verified in VJ
     (screenshots: card to ~1745, wrenches fading in), arcade_check + champ pass (ROM b1c95a5b0234).
     Then (user: "optimise aussi la préparation de la route avec le blitter") src/roadcol.s:
     the grass (period 64 half entries: G[(4 i) & 255]) = 64 words by the 68000, repeated over
     NH by ONE blit (phrase mode, A2 = GROUNDRAM, A1 = +128: overlapping forward copy, x linear
     as Burnout's $b482) running while the 68000 does the road; bridges / negative part after
     it. The road NOT by the blitter (index -> palette colour needs bit-to-pixel expansion: 8 px
     patterns at most, unverifiable on the console): 20_tracks stores the tile as pair bytes
     ((i0 x 4 + i1) x 4) and roadcol looks up a 16-long LUT per palette (2 px per access,
     .rept 38). RAM checked vs the old algorithm (scratch rccheck.py on VJ GDB dumps, ARCADE
     Arkansas: ground 31418 words + 12 bridges, negatives, 945 road rows identical). Card ->
     wipe ~0.9 -> ~0.5 s; arcade_check + champ pass (ROM e313317e45a7).
     GB TRANSITION MEASURED (PyBoy, gbrace.py path with 4 A presses, no press on the card): card
     on 4392, static until 4817 (its jingle), FADES OUT TO WHITE 4817-4877 (30 steps of 2
     frames, +8 per channel), LCD off 4878-4897, palette white to 4923 (= WIPES' clipped first
     frames), pattern tinted from 4923, full 4959, then the slide. A button on the card: LCD off
     at once (no fade). User chose "like the GB": gbmenu `fadew` (after the jingle's 430 frames;
     +1 per RGB16 field from FADEPAL), and 40_hud.py WIPES drops its first 11 white frames (VJ
     white 1808 -> 1853 = 45 frames as the GB; shortcut: VJ's load time). NOT done: hud's start
     frame must stay 0 (WBIT -> WB copy at STW = 0). arcade_check + champ pass (ROM ab6894645e4b).
     BLACK FRAMES FIXED (2026-12-06, user): 1-2 uniformly black frames right before the first
     wipe frame. Race start: ISR $8afe (OLP = $6ef50 = a STOP object: BG only) for ~5 frames
     (trap #3 at $862a), then ISR $8b10 (OLP = $c18ee = the GPU's list); its first lists showed
     nothing but a black BG (the GPU's per-line BG records; not the wipe: a green test wipe stayed
     black; a 10-frame first phase only moved the black frames). hud.s `olp` (+16, jsr at the
     3 ISRs' `move.l $c18ee,$f00020`: $8b14 / $8d14 / $8f64) keeps the STOP list for the main
     ISR's first OLPH = 4 frames (OLPN = SIG+20, reset while $c18ee = $ef500006). VJ: white
     until the wipe, no black frame; arcade_check + champ pass (ROM 5ae43bc29e0f). TIME TRIAL
     ($8f64 ISR) not run.
   - WIPE TOP LINES FIXED (2026-12-06, user screenshot sreen_bug.png: while the wipe slides right
     its top few lines lag behind): hud's `wipe` wrote WOBJ (WOT + XPOS) and its 2 CLUT colours
     late in the ISR ($c268 chain), after the OP had started the display: the top 4-5 lines used
     the previous frame's object (VJ: 2 px = 1 GB px behind, reproduced with the old code; also
     the colour one line late seen in captures). Now `wipe` stages them (WSTG = WOBJ+128, WCOL,
     WCAD, WPEND) and hud.s `olp` (the ISR's first act, before the display) applies them: same
     frame as the GPU list built with that SRC. VJ: every line's edge equal at 3 slide frames;
     arcade_check + champ pass (ROM 663bca93005f). The lost-race wipe uses the same code.
   - RACE TUNE AFTER THE FLAG (2026-12-06, user: the tune started after "1", the flag's beep cut
     it, then it went on; wanted 3 2 1 flag, then the tune). GB (PyBoy from gb_race.state as
     gbcount.py, hook 01:409d): the tune starts at GB frame 966 = "3" (747) + 219, after the GO
     (933), the flag (949-960) and its beep (960 = BEEPS 213). music.s resumed the tune at
     Burnout's start flag ($c1b1e = 0, CDF ~186). Now it also waits for CDF > BEEPS' last (213;
     CDF stops at NCD 214: the frame after the beep, the GB's 6 frames later not kept);
     60_music.py asserts NCD > that beep (else the tune would never start). VJ (GDB): JACT 3 kept
     at CDF 188 with the start given, 0 at CDF 214. arcade_check + champ pass (ROM 96aac193ef6d).
     Not heard (no audio dump).
   - GB EXPLOSION AND WRECK (2026-12-06, user: a bomb, or an opponent hit by a projectile, lacked
     the GB's explosion then the wrecked vehicle on the road, back to normal before racing on).
     GB (PyBoy, tools/gbcar.py `boom`: a bomb forced at frame 1200 from gb_race_N.state, C522 = 1,
     C523 = $75, C524 = -C1E6): 0:0e75 stops the car (C1FF = 1, speed 0); 01:562f: C1FF + 1 every
     8 frames up to 21 ($0a: 9 steps for GB car 2's racer), then $80 for ~44 frames (car hidden,
     put back mid-road: C1E6 -> 0), then 0 and the car accelerates. Steps: 5 explosion images
     (small, big, cloud x2, sparks; red / orange / yellow, the same for every car), then the car's
     own wreck (4 images back and forth for car 0, still for the others), its own colours. The
     rival hit by a projectile (01:5bbe C518 = 1, 0:0b3d draws it): stopped for C518 1..$7e = 126
     frames, explosion then wreck (not measured on screen: forcing C518 alone did not hold).
     Jaguar: Burnout's crash `$d4b6` (bombs / parked vehicles / pyramids / lava / projectile hits)
     shows step +$68 >> 4 of +$30's sequence (+$68 = 1, +2 a frame: 8 frames a step, as the GB),
     until +$68 + 2 >= +$6e. 10_cars.py: per car a GB crash sequence in the cart (A = the empty
     rider frame, B = the step's image, frames x2 2 bpp in the cart, read by the OP from ROM;
     HIDE 44 frames of empty steps after); its `$d4d6` stub calls carpal.s `xcrash` (+$30 = the
     racer's XSEQS, +$6e = XLENS = 2 x (8 x steps + 44) + 3) and `$d4e6` (its $e1 timer) is
     nopped. The explosion's colours: carpal records each racer's CLUT address (XCL); `xclut`
     (CODE + 4, called by road.s every race frame) writes them to the racer's entries 1-3 during
     steps 0-4 (XST) and its car's back once after (XON flags; Burnout's own CLUT writes left
     alone otherwise). road.s: `boom` clears SPEED (the GB stops at once); a projectile hit sets
     the opponent's +$c = 0 and +$6e = 255 (126 frames). Also fixed: the empty rider frame's OP
     objects keep their template's IWIDTH (11 phrases, DWIDTH 1): the OP read the next table on
     its row (a dotted line beside every crashing racer, old spin included): now 128 zero bytes.
     Verified in VJ (scratch xpoke.py: $d4b6's writes + xcrash's at a race clock, captures by
     frame count; mhit.py: a real shot with racer 1 60 entries ahead): player small/big blast,
     cloud, wreck, hidden, car back; opponent explosion, wreck, racing again after ~126 frames,
     its explosion colours set then restored; OP list dumped (oplist.py) to find the dots.
     arcade_check + champ pass (ROM da8ca58c37fa). Shortcuts: one sequence for every crash cause
     (the rival's GB explosion is 24 frames of 2 images, ours 40 of 5); the player is not put back
     mid-road (Burnout's restart after the crash); a wreck lower than its car (car 5, 3 GB px) is
     drawn on the car's line. Not checked: the bomb / vehicle path on screen (same stub as the
     shot), the OP reading the frames from ROM on real hardware, TIME TRIAL.
   - GB ITEM ANIMATIONS (GHOST, W, LIGHTNING) (2026-12-06, user: "les animations manquantes de
     certains bonus (le fantome, la W et l'eclair), base toi sur ce qui est fait sur GB").
     GB (PyBoy; new tools/gbitems.py -> build/gbitems, made by build.py): ghost (item 12, 01:54eb):
     C1F3 = $b0, -1 every 2 frames; 01:4544 skips the car's draw on odd frames (blinks, no colour
     change). W (item 11, 01:5506): C1F4 = $d0, -1 every 2 frames, + turbo; OBJ palette 7 (the
     car) per C1F4 & 15 goes to blue (x = 8) and back (w.json: 16 palettes per GB car + its own).
     Lightning (item 13, 01:4555): C1FB = $78, -1 a frame; a bolt while 01:4698[C1FB + 2] != 0
     (-1..-3 small, 29x74, top y 70; 1..3 big, 39x95, top y 49; |v| = place 1 centre, 2 left,
     3 right: place table 01:4693 x $58 / $28 / $88, so +-48 px), 4 frames on, 4-12 off; the car
     is NOT drawn on a bolt frame; colours (255,255,255) (205,213,255) (156,164,255). The rival
     hit (projectile or lightning, C518 1..$7e): 2 frames in "zap" colours, C518 3..$17 a dust
     cloud ((160,128,72) (248,200,112) + black on screen; one design scaled by distance, largest
     32x32), then $18..$7e the car's wreck, 126 frames in all.
     Jaguar: road.s: SHIELD = 2 x the GB's (416 W, 352 ghost: it counts frames), SHKIND (ram.inc
     RVARS+120) = 11 / 12. Ghost: vdesc adds HIDEY (2000 px up: the GPU clips the sprite whole,
     tested) to the player's descriptor +0 on odd SFRM. W: road.s passes xclut d0 = (SHIELD / 2)
     & 15 (-1 none): xclut writes WPC[car][d0] (10_cars.py, in the car's colour order) to racer
     0's CLUT entries 1-3 (XON: its own back once after). Lightning: items reads BOLTT (50_road.py:
     GB 01:469a, 120 bytes) by FREEZE into BOLTN (vdesc hides the car) and BOLTV = the previous
     frame's BOLTN (hud.s draws it: the GPU's car list shows a VBlank after hud's objects; with
     the same frame, a bolt frame showed the car and the frame after it neither); `.fr` hits
     racers 1-6 not crashing (zap). hud.s `bolt`: both images (40_hud.py BIMG, 8 bpp, white = the
     HUD's shared, blues = CLUT 240 / 241, the wipe's, free while racing) copied once into CDB
     (at the race start, cdstart), BOT[v + 3] = its scaled object (HUD scale, GB place)
     staged in BSTG (CDOBJ + 32) and copied into CDOBJ by olp at every ISR start while BPEND (the
     OP consumes scaled objects as it shows them: written by hud at any time, the bolt showed on
     some VBlanks only); the HUD object links to it (OBJ2). Opponent hit: road.s `zap` (projectile
     and lightning) = $d4b6, then carpal.s `hcrash` (CODE + 8): +$30 = HSEQS[racer] (10_cars.py:
     per car HCLOUD 3 steps of the cloud + HWRECK 13 of its wreck = 128 frames, +$6e = HLEN 259),
     +$c = 0; xclut shows the cloud's colours (CCOL) in steps < HST. This REPLACES the projectile
     hit of "GB EXPLOSION AND WRECK" (explosion + wreck, 255): the GB shows the cloud there.
     Verified in VJ (scratch itm.py: the item given by GDB, fired with C in the recipe; hold.py:
     FREEZE / SHIELD / SHKIND rewritten every frame): the 4 bolt kinds at their places, car hidden
     on bolt frames only (12-frame sweep of a real lightning: each frame bolt + no car or car + no
     bolt), opponents cloud then wreck then racing after ~126 frames, ghost blinking, W blue at x 8
     and teal at x 4. arcade_check + champ pass (ROM efc84a3062b8). Shortcuts: the hit's 2 zap
     frames skipped and its steps rounded to 8 frames (128, not 126); lightning hits every
     opponent (the GB: the one rival on screen, the others frozen); C1FB not slowed to every 2nd
     frame under the ghost (GB 01:4555); one cloud size (the GPU scales it). Not checked: the
     sound, real hardware, the W / ghost by a real pickup + fire (poked), TIME TRIAL.
   - CARD JINGLE MUTED AT ITS END (2026-12-09, user: "sur le jingle, la derniere note se joue trop
     longtemps et part dans les aigus"). menu3.bin (the card's song) plays 430 frames then its tail
     loop, a held note the GB never plays (PyBoy: silent from 430 to the fade). gbmenu.s card:
     MSONG = -1 (music.s .mute0) at 430 frames or on a button, then fadew as before. Verified in VJ
     by GDB (MSONG -1 at the jingle's end). ROM 09ebdc45ea35. Not checked: the sound itself (no
     audio dump). The user still sees a white screen: VJ's white before the start wipe is ~45
     frames, as the GB; which white is meant is not known yet.
     JagMCP (2026-12-09, `--raw` ROM, no keys): hangs at ~frame 1200, in the first menu's trap #1
     unpack: 68000 waits on $3.w at $c741d6, GPU frozen on `loadb (r16),r0` at $f030fe (LZ
     back-reference copy, r16 = $105907, valid main RAM): a game bug (our ISR without INT2, fixed
     2026-12-23, see JAGEMU). `--allraw` does not fit the 6 MB cart.
   - W COLOURS FIXED (2026-12-09, user: "le rendu du bonus W ne ressemble pas trop a ce qu'on voit
     sur GBC"). The GB writes the W colours (C1F5, 3 x 15-bit) into OBJ palette 7 from the car
     line's raster (00:2255), and its black (colour 3) turns blue too (0,65,197 at step 8); the
     frame's end holds other values there, so w.json (read at the frame's end) kept it black.
     gbitems.py wpal reads C1F5. Verified in VJ (hold.py SHIELD / SHKIND): steps 8 and 4 have the
     GB screen's 3 colours (+-4). arcade_check + champ pass, ROM b25525064854.
   - GB OPPONENTS: THE CONVOY (2026-12-09, user: "implemente la meme logique des competiteurs que sur
     GBC", chose the full GB model, one rival shown; complaint: too fast / slow). GB (01:58e1 pacing,
     01:59ec places / rival, 0:0c3f set up; PyBoy log of a full ARCADE Arkansas race): nobody drives;
     7 cars C500 steps apart (front = C50F[0]), the rearmost at C50C-C50E (steps << 8; 32 at the
     start, the player at C1DC 0), speed C50A (1/256 step per frame, the player's speed unit) +-3 per
     frame towards the pacing list C506 (bank 1: (frames, speed); $ff = two entries: the first when
     C52B < 3 and C1D7 - $cc00 <= CB54, from the first the second follows; frames 0 = jump), BABY
     -$40 / KAMIKAZE +$10; > C502 ahead of the player: C50A = $80; > C504 behind: put back there; cap
     $7000; not during the countdown (C1F0) nor while C518 (the rival hit, 126 frames; the lightning
     sets it every frame C1FB runs with a rival shown); after the FINISH (C52D $ff) -4 to 0. Place
     C52B = slot + 2 of the first car ahead (ENDURANCE: the C52C - 1 front slots only), the rival
     C516 = that car if < $78 steps ahead (FF8A), the only opponent drawn; its lateral C517 = +-$30
     on the player's side, set while there is none. Order: ARCADE / ENDURANCE 8 ids at 1:FF91 (per
     location), CHAMPIONSHIP one of 8 at 1:60d6 (FFD3 & 7), the player's id skipped.
     Jaguar: tools/gbpack.py (new) -> build/gbpack.json (27 courses read at the countdown, lists
     normalised: (frames, speed), ($ffff, 2 entries), (0, byte offset)); 50_road.py PACKS (36 longs,
     slot + 9 x set, 0 = TIME TRIAL). road.s `pack` (every race frame, first): set up while CLOCK =
     0 (S0 = the player's GB step: distance x 5 / 136, i.e. 27.2 units per step as the objects),
     then the GB's pacing; writes the 7 racers' +$66 / +$24 (distance = (slot step + S0) x 27.2),
     +$0c (PV x SPK / 10) and +$28 = RX for all (since GB CONTACTS; before: the others at the
     player's x -+ $8000, out of Burnout's racer contacts). Burnout's place
     $d820, top3 and eprog read those distances (the frame order: $c268 road, $d820, then the AI
     update $9d02 and the GPU's move: our values are rewritten each frame). vdesc hides every
     opponent but RIV (HIDEY on descriptors k and k + 8). eshot and the projectile aim at RIV; the
     lightning hits RIV (pack: zap once, HITT 126 every frame of FREEZE), zap sets HITT 126, PV 0;
     the FREEZE loop zeroing racers' speeds is gone. Verified in VJ (scratch packlog.py / fzlog.py /
     endlog.py, B held): ARCADE Arkansas: the convoy follows its list, slowed to $80 when the
     player lags, places 8 -> 6 = POSN, one rival at the countdown and in the race, on the player's
     side; ENDURANCE (player held ahead of the last car): 5 eliminations, the rearmost slots first,
     parked; lightning with a rival: it is hit, the convoy stops 126 frames, the player passes 8 ->
     5, then +3 per frame again. arcade_check + champ pass (champ: a 2nd run, GDB drop), ROM
     113c9bb551f6. Shortcuts: the GB's 01:5b26 case (all behind, last passed < 8 steps: C518 kept)
     simplified (HITT cleared with no rival); CHAMPIONSHIP order picked by the VBlank counter $4;
     hidden cars still make Burnout's engine sounds; the rival on the player's side (wrong: fixed
     by GB CONTACTS, as its contacts); the player's Jaguar pace vs GB (B only: the player bumps the sides,
     8th-6th) not tuned. Not checked: CHAMPIONSHIP places over a full race, real hardware.
   - GB CONTACTS (2026-12-09, user: "porte les collisions de la version GBC sur cette version, pense
     aussi a retirer le code qui ne sert plus"). GB: 01:5b33 the rival (none shown) at C517 = $d0 if
     C1E6 < 0 else $30: the OTHER side of the player's (player x = -C1E6; the convoy port had it on
     the same side). 01:5d18 each frame unless C518: C51F (rival shoved) != 0 -> +1, cleared at $18
     & $7f; else no contact while C526 (player bouncing) / C534 (jump) / C1FF / C1F3 (ghost), the
     rival 0-5 steps ahead (FF8A >= $72), d = px - C517 + $20 in [0, $40): c = $81 if d < $20 else
     $01; weights 01:5da8 by GB id ($60 $70 $40 $10 $80 $30 $20 $50): player >= rival or C1F4 (W)
     -> C51F = c, else the player bounces (5d7e, as the bushes' 5254: C526 = c, C527 = $62f6, C525
     = 0, C1E1-4 = 0); effect 7 both. 0:0bbe while C51F: C517 += 0:0cea[2 x C51F & $7f] (0:0d1a,
     the same > 0, when bit 7: away from the player), clamped +-$48; the byte after = the sprite's
     hop (-3..-7). 01:6299 the bounce: 4-byte steps from 1:62f6, the next every 4 frames (FF9E &
     3), ends at a byte 0 (14 steps); its 3rd byte -> C1E4 (aside, away from the rival) on a step's
     first frame, its 4th the car sprite's hop. 01:5cd3: not shoved, C52D 0, FF8A >= $6c (<= 11
     steps): C517 +-2 to the player's x; 01:5c39 the same +-1 while aiming a shot.
     Jaguar: 50_road.py turns Burnout's racer contacts off: $8bd4 `bsr.w $d174` (player vs
     racers) -> nops, $b852 (each AI racer's loop over the others in $b708) -> `bra.w $baba` + nop
     (its movem pop at $bb26 still runs). road.s `bump` (after surf; not in TIME TRIAL): RB / PB /
     PBI / RH / RGAP (VARS+160..169; RGAP = pack's d3, the rival's lead in steps), GU = a GB
     lateral unit = EDGE8 x 256 / 88 (628). Tables in road.s (WGT, SHV, SHY, BNC). Player bounce:
     SPEED 0, STUN 0, JUMPH += 2 x hop, XLAT and PREVX += push x GU x PB. Rival: RX, RH (vdesc adds
     it to the rival's descriptors). eshot: aim steering +-GU, the shot at RX (the old 48-unit
     clamp shortcut gone), no aim while shoved; `rgid` (racer -> GB id) shared. Removed: road's
     `.out` CRASH -> $107 block and LCR, pack's hidden cars $8000 aside (all at RX now).
     Verified in VJ (scratch bumplog.py, long.json, B held, ARCADE): the rival appears opposite
     the player, steers to him from 11 steps, 5 contacts: 4 rival shoves (RB $01 / $81 by side, hop
     RH), 1 player bounce (speed 0, pushed aside, the rival drives off); arcade_check + champ pass
     (champ on its 2nd run: GDB drop), ROM 8935faf362d5. Shortcuts: the player's push stops at
     Burnout's road edge (as the GB car, it cannot leave the road). The bounce's tilted frames and the
     pursuit's rest (C51C / C51D): done 2026-12-20 (SMALL GB GAPS CLOSED); C1FF = road.s CRASH, C52F =
     HURT. Not checked: the W / ghost cases, ENDURANCE, real hardware.
   - TIME TRIAL START AND ITEMS CHECKED (2026-12-16, user: "Occupe-toi du depart du Time Trial et des
     objets" = the 2026-12-09 list's (3)). GB (PyBoy, scratch gbtt.py: title Down x3 at 3830-3910, A
     at 3950 / 4170 / 4390 / 4610): TIME TRIAL starts like ARCADE: card, white, pattern, slide, 3 2 1,
     flag, clock 00:00 through the countdown. Jaguar (VJ, tt.json, every frame 1880-1996): the same,
     no black frame (olp at $8f64 works), the clock 00:01 64 frames after the flag.
     - FIXED: the start wipe's last full-cover frames showed its light colour GREY below line ~23
       (ARCADE too: frame 1565 of arc.json; TIME TRIAL 1946-1948). The full cover uses CLUT 254 / 255
       (the HUD's item icon colours); hud's `update` wrote ICOLS there at once as soon as the wipe
       left full cover, while the list on screen (built 1-2+ frames earlier) still showed the full
       cover. hud.s: WFUL (WOBJ+162) = 8 at every full-cover frame, update skipped while it counts
       down (the slide reveals the icon ~30 frames later). VJ: no grey left in 50 frames of each start.
       (A full-cover frame seen between slide frames in captures = run-to-run jitter: each capture
       is its own run, the next one's strip was as wide as the one before.)
     - Items by fire (scratch shlog.py: vj_ram's item=N, HELD = N + ROUL $80 = the roulette's end,
       fired by A in the recipe through `use`; ARCADE, B held, A every 124 frames, 13000 frames):
       no item: 8 rival shoves + 2 player bounces (+ 3 shoves under a W won at the roulette); W (11):
       77 uses, 3 shoves, 0 bounces, car in W colours; ghost (12): 78 uses, 0 contacts, the cars
       overlap (GB: W wins the contact, the ghost has none). TIME TRIAL (ttlog.py): each W picked
       gives item 4 ready + TTPICK + 1, fired by A (HELD 0). The W pickup -> roulette path:
       arcade_check. ROM cc24516afbcf, arcade_check + champ + pause_quit pass. Not checked: the
       roulette landing on 11 / 12 by chance (same `use` path), real hardware.
   - OPTIONS PASSWORD (2026-12-17, user: "passe au point 4"). GB (PyBoy, analysis/disasm bank_01
     70bb-7359): no save: 17 cheat codes (table 01:724d: count, 7 ASCII letters + handler each). A B
     Select Start or Right on PASSWORD (C1A0 row 2) types it (CAA0 $ff): 7 letters CAA2-CAA8 (0-25,
     tiles $51 + letter at map $9b67 = screen x 60, y 104; kept until power off), cursor CAA1 (Left /
     Right wrap 0-6), Up = next letter, Down = previous (wrap A-Z), the cursor's letter hidden while
     FF9E bit 3 is clear; any of A B Select Start: CAA0 = CAA1 = 0, checked: a match jumps to its
     handler: CAD5 = its mask ($aa..$ff: the 16 sets of the 4 locked racers; MUTTLEY $ff + CAF0 $ff =
     Select ends a race at the current place), CAEE 0, CB03 = CB04 = $ff (both cups won), C1A0 3 ->
     title; else effect $15 and the menu, the line gone. The GB never shows the codes (only the
     checker reads the table).
     Jaguar: tools/gbmenus.py password() (`gbmenus.py password`) -> build/gbmenu/pwglyph.png (26
     letters 8x8, transparent over the line's flat grey: same at every cell, EN = FR, asserted);
     30_menu.py modes(): the letters = 26 more images per language patch (TRANS, colours added to
     the OPTIONS palette), PASSWORDS table (racer r unlocked = CAD5 bit (1 - r) & 7: $aa -> $55,
     asserted) -> PWTAB (7 letters + $2150), PWXT / PWY / PWIMG / PWNP. gbmenu.s options: PWE / PWC
     / PWB (VARS+92..), cleared at cold boot (PWB) / options entry (PWC); while typing OBJREC gets
     the letters (13 records: its last 4 bytes over BROWS, intro only); a match: $2150 = the
     racers, CUPS |= 7, title. Verified in VJ (pwj2.json, GDB): TDHZGBB typed (Down x7 = T...),
     title, $2150 $57 (Dastardly) + CUPS 7, the racer select shows Dastardly unlocked; a wrong code:
     the menu, the line gone. ROM 484c13e48bf4, arcade_check + champ + pause_quit pass. Not done:
     MUTTLEY's Select-ends-the-race (CAF0); the GB sounds $14 / $15 (= 20 / 21): done ("GB MENU
     SOUNDS").
   - GB END OF RACE (2026-12-12, user: "retire l'animation de fin de course qui correspond à Super
     Burnout et refait la même que celle du jeu GBC"). Burnout (1P line crossing `$9740`): `$c1b1e`
     -1, `$da2e` 1, the camera brakes to a halt (player +$5e = 3, `$9392`) while the bike rides on
     (race ISR: speed untouched, `$a3c2` -> `$a67e`; the racers-past-the-line loop `$9988` puts it
     on an autopilot path, the car drifted and vanished ahead; TIME TRIAL ISR `$90e0`: speed + 1/32
     up to $c80), `$c1b18` = $b4 frames of the finish wait (`$86e2`, the main loop) then the exit.
     GB (PyBoy, gb_prefinish, place C52B forced): at the FINISH (C52D $ff) a big "1ST" / "2ND" /
     "3RD" (places 1-3 only, the same in every language: composed into the panorama's BG tiles,
     VRAM bank 1), TIME frozen, the camera follows the car slowing down straight ahead ~-4 per frame
     (148 km/h -> 0 in ~120 frames), the end wipe (WX 165) 118 frames after the line, white, podium.
     Jaguar: 50_road.py finish(): `$979c` bne -> bra (no camera stop), `$9772` / `$97ba` $b4 ->
     $7fff, TIME TRIAL `$90ec` bge -> bra (no speed-up). road.s rules `.end` every frame once
     RESULT is a place: XLAT = PREVX, SPEED = LASTSP - FDV (4 x SPK / 10) down to 0 (also into
     `$c1b2c`, the TT ISR's), FEND (VARS+82) up to FDEC 117, then TOUT (hud.s's lost wipe WIPET)
     up to WIPEN, then `$c1b18` = 1 (the wait ends: the normal exit, `$c1b1a` stays 1). road.s no
     longer clears its VARS (TOUT) while LAP < 0 if RESULT is set (the racers' reset as the race is
     left), so hud.s lost / wt / bgx give the wipe and the white BG up to the podium; gbmenu isr
     clears BG when it loads a new screen's palette (the borders black again). tools/gbcount.py
     places() -> build/gbcount/placeK.png + places.json (diff vs place 5's frame, black and orange
     only: the panorama's colour 0 around it dropped); 40_hud.py places(): the images in race RAM (ramcode),
     POT / POTW (CDOBJ linked to STOP / to WOBJ: drawn under the wipe), hud.s place (BSTG / BPEND as
     the bolt), wipe: SRC = OBJ2 (HUD -> CDOBJ -> WOBJ) while the place shows; hud.s time frozen
     once RESULT is set. Verified in VJ (warp, ARCADE Arkansas, 1st): 1ST, the car stops ~75 entries
     past the line, the wipe slides over the 1ST and the HUD, full cover, white, podium; TIME OVER
     path still to its sign; arcade_check + champ pass (ROM 4cc7388fe725). Shortcuts: the place image
     is fixed on screen (the GB's is in the panorama's tiles: it would scroll in a bend), a few
     outline corner pixels missing (the GB's colour 0 there).
     Same day (user: "vérifie aussi les places 2 et 3 et le TIME TRIAL"): GB TIME TRIAL (PyBoy, whole
     race as gbpodium empty(), C1C4 2): NO place image, clock frozen, the same stop / wipe / white /
     podium -> hud.s plc (C set = shown: RESULT 1-3 and $2152 != 0), used by .bo and wipe. The TT
     ISR has its own copy of the line crossing ($98c4, from $902c): camera stop `$9920` and `$c1b18`
     $b4 at `$98f6` / `$993e` patched as the race ISR's (the camera had stayed behind, the car
     far ahead). Test tools: vj_ram.py `place=N` (RESULT = N once set), vj_script.py `tt` (TIME
     TRIAL Arkansas; its line ~frame 3060 with warp). Verified in VJ: 2ND / 3RD drawn (place=2 / 3),
     TT: camera follows, car stops ~58 entries past the line, no place image, wipe, white, TT podium;
     arcade_check + champ pass (ROM be032d4e37a1). Not checked: places 4+ (no image by the code),
     real hardware.
     ENDURANCE win checked (user: "vérifie aussi la victoire en ENDURANCE"): GB (gb_prefinish with
     C1C4 = 3, C52C = 2, C52B = 1 forced until the line: a win needs 2 left and the player ahead,
     C52C = 1 there is an elimination -> RETRY sign): "1ST", the stop, the same wipe and white (the
     next screen came from the ARCADE scene list: not meaningful). VJ (no code change): test tools
     vj_script.py `endur`, vj_ram.py `alone` (LEFT 1, OUTM $fe: the player the last left) + warp:
     POS 1/1 + "1ST", stop, wipe, white, the next ENDURANCE course's card (Arkansas, with B released:
     held B skips it), its fade to white, the race. No change needed, ROM be032d4e37a1.
     Places 4+ checked (user): GB shows nothing for 4-8 (PyBoy, C52B forced 1-8, frame 160); VJ
     place=4 / place=8 + warp: no image, stop, wipe, podium with "Try again?" (its 1st text said
     FIRST: place= forces RESULT only, RPOS stays Burnout's real place 1). No change needed.
   - BURNOUT HOLES FILLED (2026-12-13, user: "fais en sorte que cart() remplisse les trous de
     Burnout"; 2P to be preserved). Measured which of Burnout's 2 MB the game still reads: a
     logger on trap #1 / #0 (scratch ROM: code at cart $df8000, jmp at $9f21bc / $9f2214 = the
     $3374 / $33cc handlers copied to $3100, log at RAM $11c000) in ARCADE, CHAMPIONSHIP, TIME
     TRIAL, ENDURANCE and 2P (`--cheat 000020BB:01 --cheat 000020BA:00`: split-screen race, it
     loads the same files as 1P but its own +56 objects blob), plus the 4 final track tables'
     fields +0..+12 (36 courses). Kept (~376 KB): header/entry/file table $800000-$802404, boot
     loop $99416c-$994784, init + trap handlers + unpackers $9f1ee0-$9f277c (copied to $3100),
     $802008 files 0-19 (boot: samples -> $1c20cc) and 25 27 33-35 42 44 49 50 55 59 64 72 84-86
     + $8fb7e0 / $905254 (title), $905048 (boot), the track files of fields +0..+12 ($940328-
     $941a28). Proof: every other byte randomised -> arcade_check, champ, pause_quit pass; TT,
     endurance and 2P frames identical. build.py: KEEP / KEEP_FILES / KEEP_PACKED / DEAD (the 5
     never-loaded modules), holes() (the complement, 8-byte margins), alloc() = first fit in the
     holes, else the extension; cart() and the patched modules use it; an unpatched module not in
     DEAD stops the build; at the end every kept Burnout byte (outside holes and BOOT) is checked
     against the original. Result: holes full, extension used to $c43270, 1779 KB free (was
     108 KB); ROM 1c3f41c68af8, arcade_check + champ + pause_quit pass, TT / endurance / 2P frames
     as before. Not checked: sound by ear; the 16 title-loaded files may be leftovers of
     Burnout's menus (loaded, then overwritten by gbmenu?): ~125 KB more if their load goes.
     A new Burnout path (e.g. a module or file loaded by a re-enabled mode) must add its data to
     KEEP*, else it reads our blobs.
   - GHX DRIVER ON THE 68000 (2026-12-13, user: "vas-y, porte le pilote GHX sur le 68000"; asked
     to free cart space, Jerry left for later). tools/ghx68.py: static SM83 -> 68000 translation of
     the GB driver code of bank $20 / $21 ($4000-$5058; the two copies differ in 5 operands: one
     per bank), entries 4102 init / 426c update / 405d save / 4248 reset. Registers d0.b = A,
     d1.w = BC, d2.w = DE, d3.w = HL, d4 = saved SR, d5-d7 scratch, a4 = the bank image - $4000,
     a5 = the 512-byte RAM block + $3e00 (WRAM $c200-$c33f at +0, APU registers $ff10-$ff3f at
     +$140); Z / C in the CCR with liveness (saved around clobbering code only when read), adc via
     addx; pointer reads dispatch on bit 15 (WRAM / ROM); APU writes -> src/gbapu.s (APU model =
     gbmusic.py sim(): envelopes 64 Hz, lengths 256 Hz; the wave RAM copy 4c04-4c33 -> index in
     waves.bin). src/gbapu.s: +0 init (d0 = song), +4 frame (update + channels -> 4 longs = MCH),
     +8 save, +12 reset. GB pitfall found: PyBoy reads NRx2 back as 0, the GB as written; the
     driver read-modify-writes them, so the old logged streams had wrong envelope low bits; the
     cart reads them back as written (ghx68 pyboy=False), tools/ghxtest.py builds with PyBoy's
     readback to compare. tools/ghxtest.py (Unicorn MC68000, ~2.5 min): every tune from the
     title's WRAM / APU state: its APU writes = PyBoy's log in order (frames not compared: PyBoy's
     ticks split updates; PyBoy logs the wave at 4bfe before NR30 = 0: swapped), its channels =
     sim() of its own writes frame by frame, no write outside the block: 21 / 21 OK (menu tunes
     load unheard wave RAMs not in waves.bin: reported only). music.s: race = bank $20, RAM RGHX
     $482f8 (10_cars' area now ends there), first frame reset + jingle 3, the start -> TUNES[slot]
     (music.s table, asserted = gbmusic SONGS), JING 4 / 6 / 7 save first (GB 01:52b5 / 54f7 /
     5512 call 0:00e1; 3 5 9 do not), paused: no update; menus = bank $21, RAM MGHX $146800,
     reset at menuin, init on MSONG change. SFX streams, engine, voices code unchanged.
     60_music.py: build/ghx20.s / ghx21.s generated, assembled with WAVES / NW, the 2 banks in
     the cart (16 KB each, code 10.9 KB each). Cost (Unicorn): ~1000 68000 instructions per frame
     on average, up to ~2600. Verified in Virtual Jaguar (GDB): menus' MSONG 1 0 2 3 play, race
     jingle 3 then song 13 (Arkansas), jingle 4 then song 13 again; voices 0-3 moving.
     Result: 2257 KB free (was 1779), ROM 1de16f4cd8ef, arcade_check + champ + pause_quit pass.
     Not checked: by ear (envelope low bits now differ from the old streams, as on the GB).
     Then tools/gbmusic.py no longer writes the song / menu / jingle streams (period() gone): only
     sfx*.bin, engines.bin, waves.bin (byte-identical), its log_all() / sim() kept for ghxtest;
     ROM unchanged (1de16f4cd8ef).
   - USER TEST FIXES 2026-12-13 (user's VJ play test: (1) the horizon goes down a few pixels a
     few seconds after the start, then back; (2) the opponents keep driving while paused; (3) the
     "S" bonus (the red arrow with an S = item 1, TURBO) lacks part of its GB behaviour; (4) swap
     A and C, in races only).
     (2) road.s `road`: Burnout's pause flag `$c1ab0` -> straight to `.out` (vdesc, xclut): pack
     (the convoy), items (turbo DIST, timers), shots, rules, surfaces stand still. VJ GDB: all 8
     racers' +$24 frozen while paused. (3) GB 01:54ab (item 1) = C1D0 $ff, C1D1:C1D2 255 (as the
     port) AND 0:00e1 (save) + song 8 (the TURBO jingle; RELAY's "message 8" above was this song):
     road.s JING 8; music.s saves for 4, 6, 7, 8; gbmusic JINGLES + 8 (ghxtest: jingle8 OK, 387
     frames; waves.bin unchanged). VJ: A fires item 1, RGHX song 8 then 13 again. (4) 50_road.py:
     Burnout's pad routine reads A ($81fe) for `$2054` bits 0-1 (brake, $c18d2) and C ($81fb) for
     bits 4-5 (its st.b nopped): the two column words swapped ($a2a8, $a2e2), FIRECOL = $81fe.
     VJ: C sets $c18d2 (3379 -> 0 in ~1.5 s), A sets no flag; pause still on Pause ($81fe bit 0).
     (1) NOT reproduced: VJ headless ARCADE Arkansas, B held, frames 1400-2380 (every 2 frames
     1960-2066 and 2100-2160, else 10-20): horizon rows identical. Found meanwhile (diagnostic ROM
     logging VC at mdraw / music.s entry / exit into $170000): music.s normally starts at VC 2-5
     (half-lines), but at CLOCK 3.58-4.08 s (VJ frames ~2110-2150) at 14-15 for 30 frames: the
     68000 is slowed between the GPU restart ($8b3c) and $c268 ($9dc6 / $a1be: fixed-time code), i.e.
     bus contention, at "a few seconds after the start"; mdraw (before the GPU restart) stays at
     VC 521; nothing seen on screen. Asked the user for details. ROM 4a462e2a0d9a, arcade_check +
     champ + pause_quit pass.
   - HORIZON DROP 2026-12-13 (user: "sur tous les circuits ... entre 4 et 5 secondes après le
     décompte, sur une ligne droite"). Cause: the missile entry (road.s) was the objects file's
     last entry; when the player reaches the line (last on the grid, ~3.6 s after GO) mdraw sorts
     it back to the car, ~700 entries at 24 swaps a frame = ~30 frames of long mdraw, which runs
     in the race ISR BEFORE the GPU restart ($8b1e < $8b3c): the restart ~10 half-lines late, the
     raster ISR's sky phase ends lower = the horizon down (the VC 14-15 above at music.s was the
     same delay). Fix: 20_tracks.py o1 puts the missile entry first (blank, pos 0, MEND 0): it only
     moves forward, a few entries after the line. Objects it passed sit 6 bytes lower: road.json
     contact offsets 6*i+6, road.s `find` subtracts 6 when the table offset is <= MOFF;
     arcade_check reads the W at -12/-6/0. Diagnostic ROM (VC > 10 at music.s entry -> flag):
     no hit at frames 2110-2150 (before: every frame), VC 2-6 over ~1900 race frames. ROM
     f5c3ed1e3a77, arcade_check (W moved -6, blanked) + champ + pause_quit pass. Not checked: the
     screen itself in VJ (headless rows were identical before too).
   - HUD / PLAYER GONE, CARS DOUBLED 2026-12-13 (user: ARCADE Missouri, Slag, normal, mid-pack,
     passed (Tocar Tank): car and HUD vanish, opponents doubled, until the race's end). Cause: the GB
     hit sequence (hcrash: cloud 3 + wreck 13 = 16 steps, cart) had no step after its end; the GPU
     draws step 16 for one frame before Burnout ends the sequence (+$6e = HLEN), and since the cart
     holes were filled the next blob is there (data $01b901 odd, w $c3). GPU $f0358e / $f03698 /
     $f03726 write a template's data as `(old & $7ff) | data << 8` and its DWIDTH word by OR: the odd
     data leaves bits in the template's LINK (the OP list jumps off after that racer: no player car,
     no HUD) and the width in its IWIDTH (doubled-looking cars), kept until the module reloads.
     Fix: 10_cars.py hq += its last step (a guard). Found with test/stress_batch.sh (VJ, random steering,
     ARCADE Arkansas then Missouri mid-pack, polls the 32 templates $aeac0 + 32 k: link bits != 0):
     2 of 8 runs before the fix. The crash sequence (xcrash) already ends with HIDE blank steps.
     GPU GUARD (user: "ajoute aussi la garde côté GPU"): 10_cars.py rewrites the 3 template writers
     ($f0358e / $f03698 / $f03726, 6 instructions each) as `shrq #3,r2 / shlq #11,r2 / store r2,(r15)
     / shlq #22,r0 / shrq #22,r0 / nop`: the template's LINK bits always 0 (the GPU adds the list's),
     w masked to 10 bits before the DWIDTH OR that follows. A bad triple now shows for its frame only.
   - BUG AUDIT 2026-12-13 (user: full code audit for bugs; src/*.s, build.py, sbunpack.py,
     50_road.py, 90_racers.py, 20_tracks.py runtime parts read; RAM maps of ram.inc / road.s /
     hud.s checked for overlaps: none). Fixed: (1) ARCADE quit through the pause (RESULT 0: no
     top3, TOP3 / RPOS are another race's) fell into gbmenu .arc's "not qualified" branch: podium
     "Try again?" with the previous race's racers and place ("number 0" after power-on). Now
     RESULT 0 -> $2146 cleared, the title, as CHAMPIONSHIP / TIME TRIAL. Burnout's race quit is
     * + # on pad 1 (race $a7fc, also while paused; pad 2: $acfc; the pause menu's A / B / C only
     set volumes; $a260 is the demo's exit). (3) roadcol.s comment: ZTAB has 36 longs (4 sets).
     (4) sbunpack.pack: dead `o < best_o` test dropped (output unchanged). (5) `build.py --raw`
     no longer overwrites output/'s ROM. Checked, NOT a bug: a W taken in TIME TRIAL while an
     item is held / the roulette runs is not counted in TTPICK: the GB does the same (01:5190
     `ld a,(c1f1) / and a / ret nz` before the TIME TRIAL branch and CB22's increment 01:51a4).
     New test: test/pause_quit.py (see Tools). Verified: build OK (ROM 8ab3623d9181, 108 KB
     free), arcade_check + pause_quit pass. Not run: champ check, real hardware.
   - W VANISHES AT THE CAR (2026-12-12, user: on the GB a picked W disappears, not here). GB
     (PyBoy, gb_race.state, A held, centred): road objects are freed at distance $78 (passed: the
     entry e 20_tracks.py gives them) but the contact window 01:50dd is $70-$77: the W vanishes
     at distance $70 (112), as it reaches the car's front, 8 GB steps (6.8 entries) before e. The
     port tested contacts at the player's entry = e: the W went on under / beside the car ~7
     entries before it was blanked. road.s: the contact loop uses the player's entry + HLEAD (7)
     (also LASTE / the start skip: same shift), so every road-object contact (W, pyramids,
     vehicles, bushes, posts, ramp, CHECK POINT) comes 8 GB steps earlier, as on the GB.
     Found with it: `find` matched the objects-file entry by its entry value, and the idle
     missile entry (DIST + CAR + MLEAD, blank, sorted) can hold the same value as the W next to
     it: the missile slot got blanked, the W stayed (arcade_check's W check failed). find now
     takes offset + 6 when the table offset >= MOFF (the missile slot), which is exact.
     Test tool: vj_ram.py `lat=V` (car lateral held; the W at GB x -48 = lat -30161). Verified:
     arcade_check (W blanked, type 114 with its x) + champ pass, ROM 65a80cec60e4. Not checked on
     screen frame by frame (VJ stops jitter by several entries; the car sprite hides a centred W).
   - JINGLES DONE (2026-12-04, user: "vas-y pour les jingles de course aussi"). GB (bank 1, logged
     in PyBoy from gb_race / gb_prefinish states): 0:00e1 saves the tune ($400c: position + channel
     state, flag $c339), 0:00d2 starts song B of bank $20; at the jingle's end the driver goes on
     with the tune where it was. 3 = race start (0:006f, no save; the tune itself starts at the GO,
     01:409d), 4 = CHECK POINT (01:52b5), 5 = ENDURANCE eliminated (01:4231, no save), 6 / 7 =
     shields 208 / 176 (items 11 / 12, 01:5506 / 54eb), 9 = finish (01:52e1). The $4015 calls are
     sound effects (Burnout's own stay). tools/gbmusic.py JINGLES: logged with $c339 = $ff (saved
     song 13): the end = the frame $c30e goes back (4: 151 frames, as in a real race; 6: 379, 7:
     319), header loop -1; 3 and 9 loop (168 frames from 373), 5 ends in a held note whose vibrato
     never repeats exactly (its last half looped: period()'s fallback). Played alone (no flag) 4 / 6
     / 7 run past their end into a drone: the flag is needed.
     Jaguar: music.s MENU 0 state RMV = $484f8 (48 bytes, the end of 10_cars' area, zeroed in the
     race module image; was 20 bytes at $48518): MPTR, MCH, MLOOP (current stream's loop point; 1
     = a jingle's end), MSAVE + MSCH (the tune's place and channels), JING (road.s request), JACT.
     First frame (MLOOP 0): jingle 3 until $c1b1e (Burnout's "start not given") is 0, then the tune
     from its start. JING: the tune saved (unless a jingle already plays), the jingle; at its end
     the tune resumes. road.s: hit (CHECK POINT) 4, rules (RESULT set at the line) 9, rules .out's
     first frame 5 (ENDURANCE player out, and ARCADE TIME OVER: the GB plays 5 there too, 01:427f,
     logged in PyBoy from gb_race.state braking: then its "TIME OVER RETRY?" sign), use (items 11 /
     12) 6 / 7. The menu variant now uses MLOOP too.
     Verified in Virtual Jaguar (GDB, arc.json): jingle 3 through the countdown, the tune at the GO;
     JING poked by GDB: 4 played then the tune resumed at its saved place, 7 replaced by 6 then the
     tune resumed; a real CHECK POINT (arc.json, ~102 s) played 4 from road.s; TLEFT poked to 1:
     5 at TIME 0, RESULT $ff 2 s later; arcade_check passes (ROM 6d3462bf5b2d, 641 KB free). Not
     seen: road.s's shield, line and ENDURANCE requests.
     Shortcut: 5's loop has a seam.

Known open issues:
- **BigPEmu: the game still does not run** (user test 2026-12-05 of ROM 96ecd9dc38d3, after the
  $1a0000-$1c20cc clear at go; parked by the user for later). Leads: item 7 "BIGPEMU:
  UNINITIALISED RAM" (other never-written RAM read by the race; the DSP stop / sound command
  waits in menuout and $e074). Testing needs the user away from the PC (focus). Not retried since the
  JAGEMU fixes (2026-12-23), which may be the cause.
- **2-player mode broken** (parked by the user 2026-11-27: not in the GB game): its GPU program
  (race module `$13040`, `$19eac` loaded at its `$f035fe`) still reads the old pose tables,
  whose frames are now overwritten. `$2050.w` = P2's bike choice, ignored by `carpal`.
- Night darkening (`$f224 $f280 $f2d8 $f180 $f0b0 $f33a`, from the init/frame routines of
  several Burnout tracks) processed `$4e028-$579e8`, now our track file: those 6 range operands
  point to `$b0426` (free). `$6ef60-$a38e0` (race work buffer) is still processed, not ours.
- Only one crash kind seen (tyre wall). 4 crash + 2 start/finish sequences exist.
- Twice, early in the work, a race went back to the track select around frame 680; not
  reproduced since (last builds fine to frame 1100).

## Tools and environment

- Python: `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` (not on PATH). Pillow,
  PyBoy 2.7, capstone installed. rmac: `D:\source_codes\jagstudio\buildfiles\bin\rmac.exe`
  (`asm()` in build.py runs `rmac -fr`; GPU sources need `.68000` + `.org` before `.gpu`).
- JagMCP v0.1.7: `D:\source_codes\JagMCP-v0.1.7-windows-x64\jagmcp-cli.exe --mcp`, client
  `tools/jag.py` (BIOS `../tools/jagroms/jaguar/jagboot.rom`). ~5 emulated frames/s.
  `memory_read` cannot read TOM registers (CLUT). Watchpoints work (68k and GPU).
  The original packed race module takes >600 frames to unpack in JagMCP: for JagMCP use
  `build.py --raw` (patched modules stored raw; the default build packs them since 2026-11-29,
  except the race module, raw in every build since 2026-12-06)
  and `--allraw` builds for timing-identical A/B comparisons.
- Virtual Jaguar 3.13.1 (libretro core + own frontend): `D:\source_codes\VirtualJaguar\virtualjaguar.exe`.
  **Scriptable** (2026-11-29): `--headless --frames N --dump-frame OUT` (final frame ->
  `OUT.0.png`, ~105 fps alone, 60 fps with Neuro) + `--neuro ws://127.0.0.1:PORT` = pad input
  from a Neuro API server: `test/vj_neuro.py PORT script.json` (stdlib websocket; actions
  `press_buttons`, `button_sequence` (<= 20 steps of <= 90 frames, empty buttons = wait),
  `hold_buttons`, `release_all`; the emulator refuses > 1535 queued frames, the server
  resends). `test/vj_script.py out.json ["b:400,b+left:300"]` writes the recipe from a cold boot
  through the GB menus to ARCADE FUN Arkansas (700 frames, A x 8 every 154 frames; countdown
  ~1550, race ~1800) then the given steps (prints the frame where they begin). `test/vj.sh PORT
  FRAMES OUT recipe.json [ROM] [VJ options]` runs it (OUT.0.png = last frame). A few input frames
  can be lost (timing +-~5 frames). `test/vj_ram.py PORT SECONDS [centre item=N stop=E tout warp
  qual cup tp]` logs the race / road.s / result / menu state through the GDB stub and can force
  states (see its docstring). `test/arcade_check.py [ROM]`: AUTOMATED CHECK (~1 min, exit 1 on a
  failure): the GB countdown ran, after a shot a W pickup hides the W and not its neighbour,
  the race's end sets RESULT (verified to fail on a ROM with the old road.s find).
  `test/pause_quit.py [ROM]` (~90 s, exit 1 on a failure): ARCADE race, Pause, * + # (Burnout's
  quit): back in gbmenu's title (RESULT 0, $2146 0, ROADON 1), no podium.
  `test/stress_batch.sh SEED0 OUTDIR [ROM]` (~2.5 min): 8 parallel runs with random human-like
  input (seeded), ARCADE Arkansas warped, then Missouri mid-pack, to frame 7000; its GDB
  companion `test/stress_log.py` reports OP template corruption (POLLUTED + dumps) and cart
  crash / hit sequences (SEQ); prints HUD / NO HUD per run. Rare bugs need several batches (the
  2026-12-13 one: ~1 run in 4). GDB stub (`--option virtualjaguar_gdb_stub=enabled --option
  virtualjaguar_gdb_port=N`): `test/vj_gdb.py N DELAY OUT addr:len ...` reads memory while it
  runs (no halt: a `\x03` halt ended the headless run); ~2 KB per packet, a few KB/s of host time,
  so dump only the ranges needed (2 MB is too slow); TOM registers read back unreliable. Monitor
  commands (qRcmd): disasm/regs gpu|dsp, halt, trace, watch (untried).
  Example: `python test/vj_neuro.py 47030 sc.json & virtualjaguar.exe --headless --frames
  3000 --neuro ws://127.0.0.1:47030 --dump-frame out/x ROM`.
  MAME 0.289 (`../tools/mame`) cannot run Super Burnout ("gpu: fatal endian setup").
- JagMCP debugging that worked: `cpu_get_state`/`debug_trace` with `cpu='gpu'` (registers:
  64 values, the active bank = `bank` (1 -> values 32-63); the trace stops when the GPU
  stalls); OP list = OLP `$f00020` written from `$c18ee` (words swapped): walk phrases
  (type 0 BM / 1 SCBM 3 phrases / 2 GPU / 3 branch: follow LINK and +8 / 4 STOP); heights
  are written back by the OP (0 = processed). A race takes ~10 min of host time for 800
  frames: run tests in the background, several in parallel.
- Git (read-only use): `C:\Users\MrLe9\AppData\Local\Fork\gitInstance\2.50.1\cmd\git.exe`.
- Bash `cat > file <<'EOF'` is fine; Python `.replace()` edits with escaped `\t\n` strings
  silently fail to match: prefer the Edit tool. A `b'\0'` written through a Python heredoc
  became a real NUL byte once (build.py): check with `ast.parse` after such edits.

Test recipes (`test/`):
- Run `test/arcade_check.py` after a build. Virtual Jaguar recipes: Tools above.
- `race.py ROM OUT 300,600 --keys "60:b,420:b+left,530:b+right"` (JagMCP, `--raw` ROM): the GB
  menus to ARCADE FUN Arkansas (as vj_script.py), screenshots at frames after the menus, buttons
  held from a frame. (Its frame numbers / the crash recipe below predate the GB menus.)
- Tyre-wall crash: `--keys "60:b,520:b+left,640:b+right,760:b+left"`, crash ~860-920.
- Logic check: `build.py --allraw` with and without `patches/` (rename the folder) and
  compare HUD screenshots (`build/allraw_orig.j64` is the unpatched reference).
- `watch.py ROM ADDR SIZE r|w gpu|m68k N` (env `EARLY=1` arms before the race start,
  `FR=frames` per run); `opsample.py` samples the OP list while steering.
- GB side: `tools/gbrace.py N` (PyBoy to a race with racer N; unlock mask `$CAD5=$FF`,
  racer select = 3rd A press, Right every 80 frames), `tools/gbcar.py N` (poses),
  `tools/gbsprites.py` (sprite layer at the road routine's end 0:35D8/0:38DB, OAM = car set;
  the player car uses OBJ palette 7).

## Super Burnout facts (addresses: cart `$8xxxxx-$9xxxxx`, race module RAM `$8000+`)

Boot / modules:
- Entry `$802000` -> boot loop `$99416c`; modules loaded by `trap #1` (GPU unpacker, code at
  cart `$9f226c`) from a list at `$3000` (src, dst, -1) to `$8000`, then `jsr $8000`.
  Shared vars `$2000-$20FF` (track `$20bc`, mode `$20ae`, 2P `$20ba`).
- Packed format (`tools/sbunpack.py`): long size (negative = stored raw), MSB-first bitstream.
- Modules: `$994784`, `$994e08` (title/menus), `$99e4b0` **race** (`$908e0` bytes),
  `$9d02c0`, `$9dd9b0` (track select), `$9e11cc`, `$9ea89c`, `$9ed678`.
- Cart file table `$802008`: 122 sound samples (MOD-like music).

Race module `$99e4b0` (runs at `$8000`):
- 68k code `$8000-$1088c` (listing: `tools/rdis68.py build/mods/m99e4b0.bin 8000
  build/race.asm 8000 100c6 fbfa fd38 ff22 ff76 ffca 1001e 10072 102b8 1014e 10152 102a4
  102a8 102ac 102b0 102b4 --heur 8000 10890`; GPU: `tools/drisc.py build/mods/m99e4b0.bin
  8000 12100 f03000 1960`), DSP program
  `$108a0-$120f8` -> `$F1B000`, GPU 1P `$12100-$13030` -> `$F03000`, GPU 2P `$13040`.
- VBlank ISR `$8afe` runs the game logic; GPU restarted at `$f030c0` every VBL. The GPU (not
  the 68k) builds the OP list (sorted sprite list from `$c1af0` down to `$b31dc`, 36-byte
  sprite descriptors; objects stored at `$f03e32`).
- VMODE `$7c1` = CRY + VARMOD: colours with bit 0 = 1 are RGB `R5<<11|B5<<6|G5<<1|1`.
  CLUT image in RAM `$bae70` (entry n at +2n), copied by `$10612` at race start; racer k uses
  CLUT block `$be14[k]` (entries 13/14 rewritten every frame by `$9dc6`).
- Racer structs: `$6ba0c + k*$a4` (7 racers; +$30 animation sequence, +$68 step, +$84 model).
- Bike poses: group table `$19eac` (3 groups) -> 14 pose pointers -> pose = 3 x
  (data, h, w phrases). Animation sequences `$1a308-$1a8e8`: 16-byte steps (A = rider frame,
  B = bike frame; B -1 = normal pose, 0 = nothing).
- **Not free RAM**: `$6ef60-$a38e0` (race work buffer, 1224 rows x 176 bytes, filled during
  the race), the SONG from `$168ca6` (DSP, loaded per track by the title module) and the
  samples from `$180268`. Free room used by us: the old bike/rider graphics `$252d0-$48538`
  (keep `$24e30` blank frame; 784 bytes left: code block 0x300, carpal+seqbase+stubs = 664,
  descriptor list + 32 spare entries), Burnout's static object bitmaps `$48548-$66c30` (track
  file), the per-track object files area `$a3960-$acc60` (GB objects), `$b0426-$b2b36` (old
  objects file: free but for 16 bytes touched by the night loops).

## Tracks (20_tracks.py, src/track9.s)

- Track table `$6e1c6` (stride `$56`, now a 9-entry cart copy, `lea` at `$8080`): +0..+12
  files -> `$acc60 $ad048 $ad430 $adc00` (bitmaps of Burnout types 4f-52), +16/+20/+28 (Burnout
  object bitmaps, loads REMOVED at `$80ae $80b6 $80c6`), +24 GFX file -> `$a3960` (GB object
  descriptors, templates, bitmaps), +32 TRACK FILE -> `$4854c` (was `$151874`), +36 HUD map
  64x64 4bpp -> `$be070`, +40 horizon 8bpp 1280xH -> `$130670`, +44 sky 4bpp 640x160 -> after the
  horizon (was `$145070`), +48 opponents' path -> `$afd74`, +52/+56 roadside objects 1P/2P ->
  `$a3960` + biggest GFX file (was `$b0426`), +60 road colours -> `$b2e56`, 7 words
  (heights of per-track descriptors `$24158/$24130/$241d0/$24298` + `$c1b22-26`, written at `$844e`), +$4e map path (357 x,y raw -> `$b015c`, index = position >> 11), +$52 768 bytes -> `$b2b36`.
- Track file: 4 bytes per 32 position units: word road texture row (>= `$3c8`: skid-mark rows),
  byte slope (sum 0), byte curvature (sum +-8192 = 360 degrees; drives drawing AND physics).
  Lap length `$20c0` = the packed file's size header (so never store it raw), `$20c4` = x8.
  The loader copies the first 1000 entries after the end (look-ahead). The file now lives at
  `$4854c` (up to `$66c30`: <= 22800 entries with the look-ahead); the HUD map limits to 22848.
- Lap counting is done by the GPU (`$f03346`): position >= `$20c4` -> subtract, lap +1 (+$64 long).
- Position-based data is in entries (position >> 5): objects (6 bytes: pos, type, x; `$ffff`),
  opponents' path ((pos, x, speed) longs, first long = byte offset of the start point), sound
  zones (module `$e5e6`, 16-byte (start, end, value, value), end 99999 closes a list).
- Per-track tables made 9-entry (cart): init/frame routines `$6e476`/`$6e496`, zones pointers
  `$e5e6`, opponents' speeds `$c0b0` (3 difficulties, `mulu #$80` -> `#$90` at `$be5c`). Race
  and title modules: `src/track9.s` stubs (title choice `$2052` wraps at 9; records: tracks 0-7 at
  `$2000+4t` / `+$20`, track 8 at `$2100`/`$2120`, defaults written on first use). The title's
  attract mode still picks tracks 0-7 (`and #7` at `$b332`, harmless).
- GB courses (`tools/gbtracks.py`): from the race state, `C1A0 = $42+3k`, PC = `$3DB8` loads
  course k; its segment list is at `$CC00` (4 bytes per 120-step segment: curve descriptor,
  bit 7 = other side; trailing segments with byte 2 = 0 are filler). Descriptors (ROM 3F:7AA0 =
  WRAM5 D000): 0 straight, 1-3 / 4-6 / 7-9 = in/hold/out of curves peaking at 30/40/60.
- Cart: blobs (`build.py cart()`) then patched modules, first fit in the holes of Burnout's 2 MB
  (build.py KEEP*: the bytes still read), else from `$A00000`; `sbunpack.pack` is a
  real LZ coder (round-trip checked; ratio ~ the original packer).

## GB roadside objects DONE (2026-11-27, 20_tracks.py, verified in JagMCP slot 0: GB colours,
## HUD intact). Facts found on the way:
- Palette blocks: 15 = HUD (`$8ad0` copies `$23cea` to CLUT 241-255 at race start; the CLUT
  upload `$10612` stops at entry 239; magenta in the track palettes is a placeholder), 14 = HUD
  greys/reds (+ Burnout 4 bpp objects), 8 = sky, 0-6 = racers (entries 1-3, 13, 14). GB objects
  use 13 and 7; the GB horizon uses 9-11, the sky 12 (Burnout's horizon is gone).
- `$e840` pre-scales (blitter, 32 sizes) the descriptors listed at `$6dad8` (types 36 37 25 26
  2a 2b 35 2d) at race start from their bitmaps, filling +$1c (frames table): list emptied (it
  read our GFX data and looped forever). These are the 8 bpp "$112xxx" objects.
- Objects file must be <= 10000 bytes at `$b0426` (palette follows): moved into the GFX area
  (refs 68k `$842c $9306 $93ca $bed2`, GPU 1P `$12464`, 2P `$1342c`).
- Descriptor template builder `$89ee` (called per list entry at `$8566`, after the track loads):
  +0 y, +2 OP height, +4 data, +8 x, +10 depth, +12 dwidth, +14 iwidth, +16 phrase-2 high long
  (TRANS, INDEX), +20 template address. On screen: x = `$b4` + road + x*d>>16, scale = d*sc>>15
  (32 = 1.0) -> width in x units = bitmap px * sc / 16. x is the bitmap centre (symmetric
  Burnout posts); GB bitmaps are centred on their anchor.
- Tunables: LAT = x per GB lateral unit (was 1000; ~236 since 2026-11-30, see item 7 "ROAD
  OBJECTS ON THE JAGUAR"), SC = $e0 (was 260: the GPU's
  OP scale sat8(d*SC>>15 - 4) + 4 is 8 bits; $e0 = Burnout's biggest; size not compared side by
  side with the GB yet). Collision: unknown (not the DSP; +32/+36 = 0 = no collision).
- Descriptor list: 10_cars leaves SPARE = 32 entries (-1) after Burnout's 94; 20_tracks puts
  the GB types there (t0 = 94), pointing to GFX + 40*i (same count on every track: unused ones
  are copies with their own template, since `$89ee` builds a template for every entry).
- JagMCP: ~1 min of host time per 100 race frames; run long tests in the background.

## GB horizon + palette per track DONE (2026-11-27, 20_tracks.py; verified in JagMCP on slot 0
## to 825 frames and slot 5 at the start; slots 1/2: see OPEN below)
- Horizon = GB panorama (73 rows stretched to H = 104, 236 px -> 640 + mirror = 1280), colours in
  palette blocks 9-11 (only Burnout's horizons used 144-207); sky = plain: its record `$23d6c`
  flags `$23d7c` $9000 -> block 12 (block 8's colours are written and faded by the tracks' init
  routines in CRY, e.g. `$fe44`), every pixel 1, entry 193 = GB sky top colour.
- Height caps: loader `$8350` (pad) -> `move.w #0,d6`; `$d0c0` sub.l #H; `$d0e2` 14 bytes rewritten
  (cmp.w #H / ble / moveq #H/2 / add / swap / lsr #2, since moveq cannot hold H > 127).
- RAM truth: the DSP reads the SONG at `$168ca6` (loaded by the title module `$9e50` per track,
  table `$1f0f8`), samples at `$180268` -> free race RAM ends at `$168ca6`, not `$180268`.
  Horizon `$130670`, sky right after (refs `$8218 $822c $826e $83aa`), track file moved to
  `$4854c` (Burnout static object bitmaps; refs 68k x13, GPU 1P/2P x10; the night-darkening
  ranges `$4e028-$579e8` of 6 init sites -> `$b0426`, do-while loops still touch 16 bytes).
- H = 140 fits in RAM but JagMCP's GPU stalled for good on a bus read in a busy scene (slot 0,
  ~725 frames, held B): 104 passes. OP load: see the OPEN item below.
- Per-track init routines `$6e476[t]` hold hardcoded CRY sky colours and darkening (night).
  Burnout tracks 1 and 2 also fade to night every frame (`$1014e`/`$10152` -> `$1051a`): slots
  1 and 2 now use day tracks 6 and 7 (ASSETS).
- **GONE 2026-12-24 (was OPEN): races freeze with the GB objects on courses 1 (Hawaii) and 2 (Alaska) at the start**
  (JagMCP; any horizon height, day or night assets). Analysis (2026-11-27, option 2):
  - Every line the OP list starts with BRANCH then a GPU OBJECT: the OP stops and interrupts
    the GPU (ISR `$f030xx`, ~800 cycles every ~1700: per-line road/ground CLUT entries 0/208).
  - At the freeze the GPU's main code (sprite -> OP list loop `$f03d64-$f03e4a`) has a load
    from main RAM in flight (`load (r14),r15` / `load (r15+20),r11`...) that never completes;
    the ISR never runs again (GPU trace stops; 68000 waits for the frame flag `$c1aec`).
  - The displayed OP list is well formed (BFS walk: branch, GPU object, sky x2, horizon x2,
    sprites, HUD map, STOP; all heights 0 = all processed). No overflow (lists `$3fa0`/`$4fa0`,
    2 KB each, `$47a0`/`$57a0` = second pair; 63 objects fit).
  - Not OP overload: with a GPU minimum-scale patch (removed again; to redo: 28 bytes at
    `$f039ce` = move r28,r22 / addq #28,r22 / load (r22),r22 / cmp r22,r23 / movei #$f03a98,r21
    / jump mi,(r21) / nop x6, descriptor +28 = minimum scale (pre-scaled frames are unused),
    and `$f03dc4` jump ne&pl,(r26) -> nop) only ~38 sprites remained and it still froze.
    Bisection: types 0-12 only or 13-25 only run; every other object removed, |x| <= 2400,
    SC $e0, day assets: still freezes.
  - So: a deadlock between the OP waiting at the GPU object (keeping the bus) and the GPU stuck
    on a load issued just before the interrupt; more sprites = more GPU loads = more chances.
    Likely a JagMCP arbitration issue (the GPU ISR itself loads main RAM every line fine;
    real hardware should release the bus while the OP is stopped) - NOT verified elsewhere:
    MAME 0.289 cannot run Super Burnout ("gpu: fatal endian setup").
  - **Verified 2026-11-29: Virtual Jaguar runs slots 1 and 2 without freezing** (driving to
    start+1300): JagMCP-specific. Real hardware still unverified.

## RACERS CONFINED TO THE ROAD (2026-11-29, src/gpuedge.s, 20_tracks.py)
- GB checked in PyBoy (Arkansas, A + Right held 140 frames): the GB car never leaves the road
  (blocked at the edge, the road slides), speed stays 148 km/h; roadside objects are out of
  reach, so NO roadside collisions (on-road things: bonus pyramids, holes, logs, the bridge are
  race events/items: gameplay step).
- Burnout: lateral position = racer +$28 (long, signed); GPU 1P `$f03390`: |x| >= `$10200` =
  grass -> clamp at `$16800` + speed (+$0c) -= speed/32. Replaced (64 bytes, all racers) by
  gpuedge.s: x + K*curvature (track file byte 3 at the racer's entry) kept within +-EDGE, no speed
  loss. EDGE `$d800`, K 1400: tuned on screen (the car sprite shows shifted ~K*curvature in curves,
  outwards on one side). Verified in Virtual Jaguar (slot 0 straight, slot 3 Left/Right held at
  4 times each): on the road in 6/8, half over the edge in the 2 sharpest curve shots. 2P GPU
  program not patched (parked). No grass slowdown: the player reaches 1st at ~175 mph by hugging
  the edge (balance to review with the gameplay step).

## GROUND AND ROAD (2026-11-29, 20_tracks.py groundroad(), src/roadcol.s)
(Current state, 2026-12-01: GROUND = the course's ground per half entry at `$100000`, grass and
bridge ramps, built by roadcol from ZTAB; road rows = road tile then the bridges' plank tile; see
item 7 "USER FEEDBACK FIXES" > BRIDGES. Since 2026-12-02 the tile is recoloured in NPAL GB road
palettes (item 7 "USER LIST 2026-12-02" 6). Since 2026-12-06 (item 7 "CARD -> START WIPE"): the
slot blob's tile = P x 38 PAIR bytes ((i0 x 4 + i1) x 4, 20_tracks asserts indexes < 4), read
through a 16-long LUT per palette; the grass = a 64-word period repeated by one blitter copy
(GROUNDRAM -> +128, phrase mode) while the 68000 does the road, then bridges and negatives.
The lines below are the history.)
- Burnout's road = ONE 16 bpp SCBM (OP list entry after the horizon, 22 phrases = 88 px, TRANS)
  whose data/scale the GPU raster ISR rewrites every line from line records; data = a row of the
  road buffer `$6ef60` (968 static rows x 176 bytes from the module, + skid-mark copies from row
  `$3c8`, made by `$b482`). Row: px 0-5 shoulder/kerb (hues `$98`/`$f0`/`$77`, tinted per track
  by `$fa2a` from track entry +$48/$4a/$4c -> `$c1b22-26`), px 6 road, px 7 edge line (`$fff4`),
  px 8-79 road (CRY `$77yy`, y 56-242), px 80 edge, px 81 road, px 82-87 shoulder.
  Texture row per track position = the track file word (position >> 5).
- Beyond the road: the BG register `$f00058` (VMODE has BGEN), written by the ISR every line:
  above the road from the table `$b2e56` (track entry +60 loaded at +$64; first 50 words = its
  first; r19 = `$f6` - horizon line lines), on road lines from each line record's 4th long.
- Line records (16 bytes: row data address, distance, scale/x, BG) are written by the GPU 1P
  program at `$f03978` / `$f03d00` (two copies of the loop), into buffers rotated by the 68000
  (`$66e4c..`, `$c1ac8` = write pointer, `$c1ad0` = end for the ISR, which reads them from the end
  = top line). r14 = record count = screen line from the bottom (0 = bottom). Original BG =
  sat8(hi($afd6c) - dist/152) | ($afd6c) (hue byte + brightness falling with distance); `$afd6c`
  is set by the track init routines (also read by the 68000 at `$9dd8`: left alone).
- Now: roadcol (cart; `$fa2a` = `jmp roadcol`) copies the slot's GROUND table (256 RGB words, by
  record index) to `$b0440` and writes the GB road texture into rows 0..P-1: shoulders -> 0
  (transparent: BG shows), px 6-81 = the texture (RGB). Other rows are unused. GPU: `movei #$afd6c,r20 / load` at `$f038ce` -> `movei #$b0440,r20 / nop` (alt
  r2 = GROUND); r23 = loadw(GROUND + 2*r14) in both writers (`$f03960`, `$f03ce8`; the r7
  computation interleaved there is kept). 2P GPU program not patched (parked).
- GB data: `build/gbscene/screenK.png`: ground = one colour per line, lines 94-143 (x=0; the
  road covers x=0 from line 136: line 135's colour), mapped onto ROADLINES = 105 Burnout road
  lines (flat). (A first version recoloured Burnout's grain through a brightness -> GB colour
  LUT: streaky; removed for the textures below.)
- GB ROAD TEXTURE DONE (2026-11-29, roadtex()): the GB road is a pre-drawn perspective image
  (map rows $87-$FF, palette cycling per line for motion), so it is UNPROJECTED: Burnout entry
  offset j from the camera is drawn at hs = BK/(32j+16+BD0) (BK 101600, BD0 117 fitted from the
  line records' hs (3rd long low byte) vs r22; bottom line hs BHS = $be); the GB line with the
  same relative road width (GB width = a(y - yg), fitted on lines TEX_FAR..TEX_NEAR = 104..135,
  GB line 143 = Burnout bottom) is sampled between its road edges into 76 px. Tile = P (31)
  rows, written by roadcol over buffer rows 0..P-1; track file row word = entry % P for every
  entry (Burnout's start chequer rows 768-775 dropped: GB has none). Verified in Virtual Jaguar:
  9 slots at start+650. Limits: one GB snapshot (the GB's palette-cycling phase is frozen into
  the tile), the tile repeats every 31 entries, near the camera a row spans ~6 lines (blocky).
  Rows >= `$3c8` stay the skid-mark slots (`$b482`, CRY grey marks over our RGB road).

## Scenery background notes (2026-11-27; user chose FULL GB scenery: own palette per track, GB
## panorama at full height, GB roadside objects). Historical findings: where they disagree with
## the DONE sections above, those win.

- Burnout race screen objects (OP list built by the 68000, header copied by `$a1be` from
  `$66e3c`): sky = 4 bpp 640x160 (track entry +44 -> `$145070`, palette block 8 = idx 64,
  y=2), drifting by itself and scrolling at ~half the horizon's rate (parallax: it cannot carry
  mountain parts); horizon = 8 bpp 1280x66 (+40 -> `$130670`, idx 0, colour 0 transparent),
  bottom anchored at line `$6e4d2 - $c1aa0` (hills move it), height was capped at 66 by `#$42`
  at `$d0be`, `$d0e2`, `$d0ea` (routine `$d0aa-$d10a`, 1280 bytes per row `#$500`; now H); the
  loader (`$8342`, `moveq #$42` at `$8350`) padded the file to 66 rows (now no padding).
- Palette: track entry +`$52` = 256 RGB triplets copied to `$b2b36` (16-colour blocks; racers'
  blocks swapped by `$bcbc..`, converted to the CLUT image `$bae70`). Shared by EVERYTHING: the
  horizon (8 bpp, entries 0-218 on America), 8 bpp roadside objects (entries 0-124 seen), 4 bpp
  objects/racers (idx 8/16/24/32/120...), sky block 8. No free entries while Burnout objects stay.
- GB panoramas (`tools/gbscenery.py` -> `build/gbscene/panK.png`): upper race region lines 0-72
  (gradient + clouds + mountains), 236 px wide (map columns 236-255 are other tiles; the GB
  never wraps: courses never turn 360 degrees), New York only 160 wide; 32-45 colours each.
  Most panoramas have clouds from row 0, so the whole 73 rows are kept (stretched to H).
  Horizontal: panorama stretched to 640 + its mirror = 1280 (seamless).
- GB segment bytes: byte 1 = HILLS (01:4149: table 01:4711 indexed 2*byte1 (+1 with bit 7)
  holds -1/0/+1 slopes, affects the speed; 0x88 = flat) -> can feed Burnout's slope byte later;
  byte 3 = race EVENTS per third of segment (01:621e / 01:6391: table 01:641c, 3 bytes per
  value, types 0-4: jumps etc.; each course uses its own value range); byte 2: next item.
- GB segment byte 2 = ROADSIDE OBJECT PATTERN (verified 2026-11-27 by forcing it in the CC00
  list of a running race: 0x19 everywhere -> pine trees/logs everywhere, 0x22 -> no objects;
  road surface (stone/dirt), holes and the bridge did not change). Values 0x19-0x22 and
  0x6c-0x70. The code reading it is NOT one of the 8 `ld hl,$c1d7` sites (01:4149, 437a, 5925,
  5afa, 621e, 6391, 05:7d7b, 05:7daf): it goes through another pointer. Ruled out: C1EC,
  C506 (-> ROM list, 6-byte entries walked by 01:58e1: probably the bonus pyramids), 0:2ca2
  (hills rows). 01:56e9 = 8 x 21 (bank, frame pointer) triplets = the 8 racers' car frames.
  Seen roadside objects (Arkansas-like default race): pine trees, rocks, bushes, red signs,
  posts, bonus pyramids (explode when hit), holes, a bridge over water, dirt road stretches.
- GB roadside objects EXTRACTED (`tools/gbobjects.py` -> `build/gbobj/objects.json` + PNGs),
  measured not decoded (the byte-2 reader is still unknown): in the gb_race.state race, byte 2
  forced to each value, timer frozen, player kept centred (C1E2-C1E6 = 0); objects followed
  in the sorted list C6A2 (slots C6xx: bank, frame lo, frame hi, attr, x, y; x wraps < 0).
  Pattern = [(step 0-119, lateral (x-88)/(y-110): ~+-2.6 roadside, ~+-1.8 road edge, 0 on
  the road), type, attr, palette number]. The pattern table is global (other courses' values
  work in the Arkansas race). 82 values, 7 empty (0a 16 22 2e 6d 72 74).
  Frames in ROM: rom[p-1] = n 8x16 sprites, word at p = tiles (same bank, 32 bytes each), then
  n (dy, dx); a type = run of growing frames (named by its largest). Colours: an object brings
  a palette NUMBER, allocated to OBJ palettes 0-4 (0:1115; numbers in C801, C803...C809), colours
  in ROM table 2E:71E1 (6 bytes = colours 1-3). So colours belong to the pattern, not the course.
- GB race timer = C52A (BCD, counts down; freeze it at 0x99 to log long runs).
- BURNOUT ROADSIDE OBJECTS (step 2, 2026-11-27): track objects file (+52 -> `$b0426`) entries =
  (word position in entries, byte TYPE, byte vertical offset, word x: +-1000 roadside). Drawn
  by the GPU 1P program (`$f03890..`: walks from the camera racer's +`$3c` pointer; `$afd6c`
  set by the track init routine). TYPE indexes the descriptor pointer list `$23f9c` (the same
  list as the racers, relocated by 10_cars; America uses types `$20-$3e`, list = 95 entries).
  Descriptor (40 bytes): +4 bitmap, +8 depth (2 = 4 bpp, 3 = 8 bpp, 4 = 16 bpp), +12 width in
  phrases, +16 flags, +20 OP template (2 phrases; phrase 1 high word: bit 15 TRANS, bits 6-12
  IDX: 4 bpp CLUT block = IDX*2 entries, e.g. `$9c00` -> IDX `$70`), +24 height, +26 object
  scale (OP 3.5 fixed point: on-screen scale = distance factor * this >> 15, `$20` = 1.0),
  +28 frames table (0 everywhere: no pre-scaled frames), +32/+36 probably collision (DSP).
  On screen: x = `$b4` + road offset + x * dist; y = `$f8` - (height + vertical offset) * scale.
  ONE bitmap per type, scaled by the OP (SCBM). Bitmaps: module static data `$48548-$613xx`
  (shared types: tyre walls, chevrons, stands...) and the 4 per-track files (track entry +16..
  +28 -> `$aa980`, `$a86a0`, `$a3960`, `$a5fa0`). 4 bpp objects on America: CLUT blocks 13/14.
  Plan for GB objects: 4 bpp bitmaps at GB size x1 (the OP doubles them via +26), own
  descriptors + OP templates (choose the CLUT block; up to 5 GB 3-colour palettes per block),
  per-track objects file rebuilt from the GB patterns (segment byte 2), bitmaps in a per-track
  file. Unknown yet: collision fields (+32/+36, DSP), what the 8 bpp BM objects at `$112xxx`
  in the OP list are (mirrored pairs, pre-scaled sizes), the HUD's palette entries.
- Restarting a course with the scene trick: the car stops after ~100 steps (state left from
  the previous race); logging works better from build/gb_race.state (its own course).
- GB objects on screen: 0:31a9 sorts (39:7709) the list at C6A2 and builds the per-line
  descriptors C655+ (bank, frame pointer; frame pointer - 1 = height). Big near objects (e.g.
  the pine at the right of the Arkansas start) are drawn in BG tiles, not in this list. A
  course restarted by the scene trick (tools/gbtracks.py) does not move with A held from the start (segment stays
  CC04): press A again after the intro (edge) before holding it.

## How 10_cars.py works (keep consistent when extending)

- `src/gpupose.s` (32 bytes at GPU `$f03486`): r18 = r13 - 32 - 32*group, r13 walking a
  relocated copy of the descriptor list `$23f9c-$24118` (refs patched: 68k `$8568`, `$bdd8`;
  GPU `movei` at `$f03408`, `$f039aa`, `$f03b76`, immediates word-swapped) with 3 per-racer
  group tables just below it.
- `src/carpal.s` + generated `build/cars.s`: `carpal` (hooked at `$10612`, run at race start
  and again later: it rebuilds everything from per-car tables, so it is idempotent) deals the
  cars to the racers: colours (COLS -> CLUT), pose lists (LISTS -> GPU group tables), sequence
  copies (SEQB -> BASES), and rewrites the fixed-racer immediates `$a482`, `$a6b6` (racer 0),
  `$aa3c`, `$ac70` (racer 1). `seqbase` + one 24-byte stub per `move.l`/`cmpi.l #seq,$30(aN)`
  site (`$912a $9156 $95d2 $9610 $9a50 $b95c $b97a $b9c4 $b9e4 $d296 $d2b4 $d30c $d32a $d4d6
  $d528 $d566 $d5ae`) adds the racer's sequence copy base (BASES).
- rmac: expressions are evaluated LEFT TO RIGHT, no operator precedence (`BASES+4*K` =
  `(BASES+4)*K`: write `4*K+BASES`); `.p` is not a usable local label (size suffix).
- Crash rider frames must stay valid pointers (an empty 1x1 frame): writing -1 broke the
  display and the race. Start/finish sequences: A is the whole rider+bike image and B is -1
  (nothing more drawn), so A must stay the car (blanking it hides the car at the start).
  The GPU writes a sequence frame's DWIDTH, not IWIDTH (the template's stays: 11 phrases on the
  rider objects): a frame narrower than its object's IWIDTH needs zeros after it.
- GB car racer order: 0 Slag Brothers, 1 Dick Dastardly, 2 Rufus Ruffcut, 3 Peter Perfect,
  4 Ant Hill Mob, 5 Army Surplus Special, 6 Penelope Pitstop, 7 Red Max.
- 8 cars, 7 racer slots (2026-11-29): `$214e.w` = GB car 0-7 (menus; read by carpal and hud.s),
  `$204e.w` = Burnout bike 0-6 (stats) = the car, but 2 for Red Max. Red Max shares the RAM
  region of car SH = 2 (Rufus Ruffcut, the biggest; 10_cars asserts it): frames, poses, pose list,
  sequence copy. Player = 7 is dealt as player = SH, then racer 0 gets car 7 (Ruffcut sits out).
  Both versions of the region are cart blobs (RBS/RB7, 24 KB each); carpal copies the needed one
  when `SHARED` (a word in its code, reset by a module reload) differs. 784 bytes left in AREA.
  Verified in Virtual Jaguar (unlocked test build): Red Max in the racer select, race (car,
  steering, HUD portrait). Not seen: a Red Max crash/finish, a Ruffcut race after a Red Max race
  without a module reload (the copy-back path).
