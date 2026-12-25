# Wacky-Races-Jaguar

[![AI-assisted: Claude Code](https://img.shields.io/badge/AI--assisted-Claude%20Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)
[![License: Unlicense](https://img.shields.io/badge/license-Unlicense-blue.svg)](LICENSE)
[![Platform: Atari Jaguar](https://img.shields.io/badge/platform-Atari%20Jaguar-red.svg)](#)

**English** · [Français](#français)

A port of the Game Boy Color game **Wacky Races** (Infogrames, 2000) to the **Atari Jaguar**,
built on the engine of the Jaguar game **Super Burnout** (Shen / Virtual Xperience, 1995).
Made with **[Claude Code](https://claude.com/claude-code)**, Anthropic's AI coding assistant:
the code in this repository (ROM builder, patches, reverse-engineering and test tools) was
written by Claude Code, directed and play-tested by a human.

> **Branch `feat/super_burnout_engine`: work in progress.** The first approach (a static
> SM83 → 68000 recompiler running the whole Game Boy game, with an emulated Game Boy picture)
> is on the `main` branch. It works, but runs at about half speed on a real console. This
> branch takes another route: a real Jaguar racing engine, fed with the Wacky Races content.

### How it works

- **Super Burnout's engine is kept** (68000 game code, GPU road and sprite renderer, DSP sound):
  it already runs at full speed on the console. The build starts from the original Super
  Burnout cartridge and changes it.
- **Modules**: Super Burnout is made of overlay modules (title, menus, race, results...) packed
  with an LZ format that the GPU unpacks into RAM at `$8000`. `tools/sbunpack.py` unpacks them.
  `build.py` applies the patches of `patches/` to the unpacked modules, stores the changed
  modules (and the patches' data) in the parts of Burnout's 2 MB the game no longer reads
  (`KEEP` in `build.py` lists the parts still used), then from `$A00000`, packed again like the original ones
  (the race module unpacked, to load faster: the format has a "stored" mode that the game's
  unpacker handles) and points the boot loop at them. New 68000 code is
  written in `src/*.s` and assembled with `rmac`.
- **Wacky Races content** is taken from the Game Boy Color ROM with PyBoy: `tools/gbrace.py`
  plays the game up to a race (any of the 8 racers), `tools/gbsprites.py` rebuilds the sprite
  layer at the end of the road loop (when the cars' tiles are all in video memory) and
  `tools/gbcar.py` extracts the player car's poses (straight with its two bounce frames, four
  steering levels each side) and its explosion, `tools/gbitems.py` the items' effects (bolts,
  dust cloud, W shield colours). The Game Boy pixels are enlarged without any smoothing.

### Status

- Done: ROM builder (identical game when nothing is patched); in the race, the 7 motorbikes are
  replaced by the cars of the 8 Game Boy racers (the Slag Brothers, Dick Dastardly, Rufus Ruffcut,
  Peter Perfect, the Ant Hill Mob, the Army Surplus Special, Penelope Pitstop, Red Max): the
  race now has 8 racers, as on the Game Boy (places, POS n/8, points, ENDURANCE). The player
  chooses a racer in the Game Boy menus (below); the racer who had that car drives the Slag
  Brothers' car. Each racer keeps the grip, acceleration and speed of a Super Burnout bike (Red
  Max those of Rufus Ruffcut's). Cars are enlarged ×2 (their wheels turn as on the Game Boy, centred on their place), with their
  straight and steering poses (3 levels each side) and their
  own colours; far racers are scaled by the Object Processor as the bikes were. The start-line
  and crash animations use each racer's own car (in Super Burnout's own crashes the car spins
  instead of the rider being thrown; explosions and hits are the Game Boy's, see the items). A
  small GPU patch (`src/gpupose.s`) gives each racer its own pose tables, and 68000 stubs give
  each racer its own copy of the animation sequences. Everything fits in the space of the old
  bike and rider graphics.
- Done: the 9 Wacky Races courses (Arkansas, Hawaii, Alaska, Missouri, New York, Michigan,
  Oregon, Nevada, Mississippi) replace Super Burnout's 8 tracks, plus a 9th track slot. Each
  course keeps the Game Boy curves with their strength (`tools/gbtracks.py` reads the courses'
  segment lists; `patches/20_tracks.py` turns them into Super Burnout track data: lap length,
  curves, flat road); each slot still borrows some data of a Super Burnout track (the 9th
  Germany's), such as its track routines. The HUD map and the roadside objects follow the new
  layouts. The Game Boy courses are not real closed circuits: left and right turns are
  adjusted by a few percent so that a lap closes, and the HUD map shows a winding path.
- Done: the Game Boy roadside objects (trees, rocks, signs, huts...) with their colours, placed
  as on the Game Boy (`tools/gbobjects.py` measures each roadside pattern in the Game Boy game;
  `patches/20_tracks.py` places them). As on the Game Boy, they are out of reach.
- Done: each course's Game Boy panorama (sky, clouds, mountains, scenery) as the horizon, with its
  own colours, down to the road (New York's lit city, Mississippi's village...;
  `tools/gbscenery.py` captures the panoramas); at hill crests its bottom colours carry on down
  to the road, as the Game Boy's panorama comes down with it.
- Done: Game Boy ground and road: the ground has each course's Game Boy colour bands
  (one colour per screen line); the road has each course's Game Boy texture (stones, dirt, ice,
  crops, night asphalt with its centre line...), unprojected from the Game Boy screen into Super
  Burnout's road rows, scrolling with the car. No kerbs, edge lines or start chequer. The road
  changes colour as on the Game Boy (Arkansas's dirt stretches, Hawaii's sand, Alaska's ice
  bands...: `tools/gbroadpal.py` measures the Game Boy road palettes along each course), and the
  Game Boy hills are real slopes (`tools/gbhills.py`). New York's night and Michigan's fog: as
  on the Game Boy, the road, the ground and the roadside objects fade into black / white with
  distance.
- Done: the cars stay on the road, as on the Game Boy (no driving on the grass, no slowdown at
  the edge; the Game Boy roadside objects are out of reach there too).
- The Game Boy menus, rebuilt natively (`patches/30_menu.py`, `src/gbmenu.s`, captured by
  `tools/gbmenus.py`): boot logos and credits, animated intro, language sign (6 languages),
  title with an animated road, the 4 modes and Options (its sign falls in as on the Game Boy), animated racer choice (scrolling
  scenery and description, transitions), challenge or course choice (Muttley pulls the next sign
  in, the challenges show their courses' pictures in turn), course card (fading in from white),
  then, as on the Game Boy, white, the Wacky Races pattern fading in and sliding off to the right
  over the race, then the race
  with the chosen car and course. All 8 Game Boy racers, Red Max
  included; as on the Game Boy, Dick Dastardly, Peter Perfect, the Army Surplus Special and Red
  Max are locked at first (silhouettes, a text saying which CRAZY CUP win unlocks them; they
  cannot be chosen until unlocked: see the podium below).
- Arcade chains its challenge's 3 courses. The race HUD is the Game Boy's (`tools/gbhud.py`,
  `patches/40_hud.py`, `src/hud.s`): portrait (its face by the place, shaken when hit), BONUS, LAP ring (race progress), POS, TIME
  countdown (Game Boy start values per course and difficulty, +65 s per lap) and speed in km/h
  or mph.
- Road objects (`patches/20_tracks.py`, `patches/50_road.py`, `src/road.s`): the Game Boy's W
  bonuses, bonus pyramids, parked vehicle, bushes, bridge posts and ramps, read from the Game Boy
  ROM, on the road at the Game Boy's places (all objects, roadside ones too, now sit as close to
  the road and at the same size relative to the cars as on the Game Boy; the player starts last
  as in the Game Boy's Arcade; the perspective is the Game Boy's: the view reaches as far, about
  one course segment, and objects have the Game Boy's size at each distance). Driving into one has the Game
  Boy's effect: a W disappears and
  starts the item roulette, a pyramid or a vehicle explodes the car (the Ant Hill
  Mob takes pyramids as bonuses), bushes and posts stop it. Ramps make the car jump (from a
  minimum speed; a small hop when slow), over Mississippi's river and Hawaii's lava.
- Special surfaces of the Game Boy, drawn and with their rules: bridges and Nevada's level
  crossings (speed limited), Mississippi's river (crawl through it unless you jump), Hawaii's lava
  (explodes unless you jump or have a shield), Alaska's ice (the car slides). They lie exactly
  where the Game Boy puts them, and the road and the ground fade into them over the shores as
  on the Game Boy.
- Items: a W starts the Game Boy roulette in the BONUS box, then **C** uses the item: turbo
  (one big or three small), three homing projectiles that stop the opponent they reach (two
  kinds), the W shield (turbo too, the car's colours cycle to blue), the ghost shield (the car
  blinks), or lightning (bolts strike around the car at the Game Boy's places and times, the
  rival on screen hit). As on the Game Boy, an exploding car shows the explosion,
  then its wreck on the road, then is back to normal; a hit opponent (projectile or lightning)
  shows a dust cloud, then its wreck.
- Opponents as on the Game Boy (`tools/gbpack.py`): nobody drives them, a convoy of the 7 cars
  does, a fixed gap apart, at the speed of each course's Game Boy pacing list (by difficulty),
  slowed when far ahead of you and brought back when far behind; your place is the number of
  cars ahead, and only the rival (the first car ahead, if close) is shown; it appears on the other
  side of the road and steers towards you when close (for about 40 frames, then it rests a while,
  shorter in KAMIKAZE). Hitting the rival (projectile or lightning)
  stops the whole convoy for about 2 s.
- Collisions with the rival as on the Game Boy: the lighter car (each racer has its Game Boy
  weight; with the W shield, always the rival) is knocked aside with a hop; knocked, your car
  stops and bounces away for about 1 s, tilted. Super Burnout's own collisions between vehicles are off.
- Opponents' shots, as on the Game Boy (not in Time Trial): the racer just ahead leaves an oil
  slick (stuns you about 2 s: the car swerves left and right) or a bomb (explodes the car) on
  the road; how often depends on that racer and the difficulty. Shields protect.
- The race starts as on the Game Boy: no camera fly-in, no "ready, set, go" voice, the Game Boy's
  3, 2, 1 and flag (`tools/gbcount.py`), and the car leaves at once (no burnout, no start pose).
- Game Boy rules: Arcade races on its own 9 Game Boy courses (with two CHECK POINTs, +65 s each),
  the other modes on theirs; a race is one pass of the course at the Game Boy's pace (~3 min);
  TIME 0 loses the race; places 1-3 go on to the next course of the challenge, otherwise the
  course's card offers A = try again, B = quit.
- At the finish line, the Game Boy's end of race instead of Super Burnout's: a big "1ST" / "2ND" /
  "3RD" for the first three (not in Time Trial, as on the Game Boy), TIME frozen, the camera follows the car as it slows down to a stop,
  then the Game Boy's wipe, white, and the next screen.
- After an Arcade race, the Game Boy podium (`tools/gbpodium.py`): the three leading racers and
  the Game Boy's texts in the chosen language, typed in its box (your place, next challenge,
  "Try again? A=Retry / B=Quit", the cups won). Winning FUN and SUPER unlocks the CRAZY cup;
  winning CRAZY with Slag, Penelope, Ruffcut or the Ant Hill Mob unlocks a locked racer, then
  the Game Boy's PASSWORD screen (Muttley's sign: the password of your unlocked racers, also
  after the CRAZY cup is announced); winning CRAZY plays the Game Boy's ending (your racer's own
  scrolling text in the chosen language, `tools/gbending.py`), credits (A skips) and THE END,
  then the title; after another cup, back to the challenge select. When
  the time runs out, the Game Boy's "TIME OVER / RETRY ?" sign instead (A = yes, B = no), after
  the Game Boy's wipe to white, falling on Dastardly's car as on the Game Boy.
- Endurance follows the Game Boy rules: its own 9 courses in a row, six CHECK POINTs each; at
  every CHECK POINT and at the finish the last racer is eliminated (POS shows place / racers
  left, no TIME); be the last one left to go on to the next course, otherwise the Game Boy's
  "RETRY ?" sign (falling on Dastardly's car) offers A = try again, B = quit.
  Winning the ninth course plays the ending, credits and THE END (as winning CRAZY).
- Championship follows the Game Boy rules: 9 courses in a row (the Time Trial roads with their
  own bonuses), points by place (100, 80, 60, 40, 30, 20, 10), after each race the podium with
  your points and the eight racers' scores, after the ninth your final place;
  first of the standings: the ending, as Endurance.
- Time Trial follows the Game Boy rules: alone, the clock counts up (MM:SS), each W bonus gives a
  small turbo; at the finish the podium tells your time and the Turbo bonuses picked up, a better
  time becomes the course's record (shown on the course select), then back to the course select.
- Music: each course plays its Game Boy tune with the race jingles (start, CHECK POINT, shields,
  elimination, time over, finish), and the menus play theirs (intro, language, title, options, racer and
  course select, course card, podium, password, ending, THE END), played by the Game Boy's own sound driver translated to
  the 68000 (`tools/ghx68.py`, from the Game Boy scores; `tools/ghxtest.py` checks it against
  the Game Boy) through Super Burnout's sound mixer with Game Boy waveforms. Super Burnout's own
  sound effects (motorbike engines, skids, crashes) and its speech ("best time"...) are off;
  in the race, the Game Boy's sound effects play as on the Game Boy (engine, countdown, roulette,
  items, explosions, ramp, obstacles, collisions with other racers, projectile hits, opponents'
  shots, stunned), and in the menus too (cursor, options and password, the falling signs). Unlike
  the Game Boy, the engine keeps running under the roulette's sound (its own mixer voice).

### Building

Requirements:
- Python 3 with Pillow, PyBoy and capstone (`pip install pillow pyboy capstone`),
- JagStudio, for `rmac` (`JAGSTUDIO` = its directory, default `D:\source_codes\jagstudio`),
- the original ROMs, in the parent directory:
  - *Super Burnout (World).j64* (SHA-1 `9a58bc0c8843fd00a2871c01b91fec206408bf80`, or
    `BURNOUT_ROM`),
  - *Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc* (SHA-1
    `dba18064c886cebe4c4be80f941622f377adab98`).

```
python build.py            # build/wacky.j64 (6 MB: the Jaguar's whole cartridge space), copied to ../output
python build.py --allraw   # also stores the unchanged modules unpacked (test build, faster loading)
```

The first build plays the Game Boy game in PyBoy to extract the 8 cars and the other Game Boy
assets (several minutes; an asset is made again when its tool in `tools/` is newer). The ROM
is copied to `../output` as `Wacky Races (Jaguar - Burnout engine).j64`.

### Tools and tests

- `tools/rdis68.py` (recursive 68000 disassembler), `tools/drisc.py` (GPU/DSP disassembler),
  `tools/oplist.py` (walks an Object Processor list in a memory dump).
- `tools/jag.py`: client for JagMCP, a cycle-accurate Jaguar emulator with a control protocol.
  `test/race.py ROM OUTDIR 300,600 --keys "100:b,420:b+left"` boots a ROM, starts the first
  race and takes screenshots; `test/watch.py` stops on memory accesses; `test/opsample.py`
  samples the object list while steering.
- `test/arcade_check.py [champ|race2]`: automated check in Virtual Jaguar after each build (~1 min):
  an ARCADE race (countdown, item pick-up, result), or with `champ` a CHAMPIONSHIP race (result,
  the 8 places' points), or with `race2` ARCADE's 2nd course (each on-road object once, ~2 min).
- `tools/shadetest.py`: checks the road shading of New York / Michigan (`src/road.s` `shade`) in a 68000
  emulator (needs `unicorn`), after `build.py` (~40 s).
- The ROM also runs in jagemu, an emulator with the console's timing and random RAM at power-on
  (`jagrun --dirty-start 7`): it shows late frames and unset variables that Virtual Jaguar hides.
  It runs in JagMCP too (cycle-accurate, PAL, ~5 frames/s): menus, ARCADE and TIME TRIAL checked.

### Legal

**No ROM is included.** You need your own copies of *Super Burnout* for the Atari Jaguar and
of *Wacky Races (Europe) (En,Fr,De,Es,It,Nl)* for the Game Boy Color. The ROM built from them
contains both games' data: do not distribute it. Super Burnout, Wacky Races and the original
games belong to their respective owners. This project is not affiliated with them. The code
in this repository is public domain (see [LICENSE](LICENSE)).

---

## Français

**[English](#wacky-races-jaguar)** · Français

Un portage du jeu Game Boy Color **Wacky Races** (Infogrames, 2000) sur **Atari Jaguar**,
construit sur le moteur du jeu Jaguar **Super Burnout** (Shen / Virtual Xperience, 1995).
Réalisé avec **[Claude Code](https://claude.com/claude-code)**, l'assistant de programmation
IA d'Anthropic : le code de ce dépôt (constructeur de ROM, patchs, outils de rétro-ingénierie
et de test) a été écrit par Claude Code, dirigé et testé manette en main par un humain.

> **Branche `feat/super_burnout_engine` : travail en cours.** La première approche (un
> recompilateur statique SM83 → 68000 qui fait tourner tout le jeu Game Boy, avec une image
> Game Boy émulée) est sur la branche `main`. Elle fonctionne, mais tourne à environ la moitié
> de la vitesse sur une vraie console. Cette branche prend une autre voie : un vrai moteur de
> course Jaguar, alimenté avec le contenu de Wacky Races.

### Fonctionnement

- **Le moteur de Super Burnout est conservé** (code de jeu 68000, rendu de la route et des
  sprites par le GPU, son sur le DSP) : il tourne déjà à pleine vitesse sur la console. La
  compilation part de la cartouche Super Burnout d'origine et la modifie.
- **Modules** : Super Burnout est découpé en modules (titre, menus, course, résultats...)
  compressés dans un format LZ que le GPU décompresse en RAM à `$8000`. `tools/sbunpack.py`
  les décompresse. `build.py` applique les patchs de `patches/` aux modules décompressés,
  range les modules modifiés (et les données des patchs) dans les parties des 2 Mo de Burnout
  que le jeu ne lit plus (`KEEP` dans `build.py` liste celles encore utilisées), puis à partir
  de `$A00000`,
  recompressés comme ceux d'origine (le module de course non compressé, pour charger plus vite :
  le format a un mode « stocké » que le décompresseur du jeu sait lire) et fait pointer la
  boucle de démarrage dessus. Le nouveau code 68000 est écrit dans `src/*.s` et assemblé avec
  `rmac`.
- **Le contenu de Wacky Races** est tiré de la ROM Game Boy Color avec PyBoy :
  `tools/gbrace.py` joue jusqu'à une course (avec n'importe lequel des 8 pilotes),
  `tools/gbsprites.py` reconstruit la couche des sprites à la fin de la boucle de la route
  (quand toutes les tuiles des voitures sont en mémoire vidéo) et `tools/gbcar.py` extrait les
  poses de la voiture du joueur (tout droit avec ses deux images de rebond, quatre niveaux de
  virage de chaque côté) et son explosion, `tools/gbitems.py` les effets des objets (éclairs,
  nuage de poussière, couleurs du bouclier W). Les pixels Game Boy sont agrandis sans aucun lissage.

### État

- Fait : constructeur de ROM (jeu identique quand rien n'est modifié) ; en course, les 7 motos
  sont remplacées par les voitures des 8 pilotes Game Boy (les Slag Brothers, Dick Dastardly,
  Rufus Ruffcut, Peter Perfect, l'Ant Hill Mob, l'Army Surplus Special, Penelope Pitstop, Red
  Max) : la course compte maintenant 8 pilotes, comme sur Game Boy (places, POS n/8, points,
  ENDURANCE). Le joueur choisit son pilote dans les menus Game Boy (plus bas) ; le pilote qui
  avait cette voiture prend celle des Slag Brothers. Chaque pilote garde l'adhérence,
  l'accélération et la vitesse d'une moto de Super Burnout (Red Max celles de Rufus Ruffcut).
  Voitures agrandies ×2 (leurs roues tournent comme sur Game Boy, centrées sur leur position), avec leurs poses tout droit et en virage (3 niveaux
  de chaque côté) et leurs propres couleurs ; les concurrents lointains sont mis à l'échelle
  par l'Object Processor comme l'étaient les motos. Les animations de départ et de chute
  utilisent la voiture de chaque pilote (dans les chutes propres à Super Burnout, la voiture
  tourne sur elle-même au lieu du pilote éjecté ; explosions et coups reçus sont ceux du Game
  Boy, voir les objets). Un petit patch GPU (`src/gpupose.s`) donne à chaque pilote ses propres
  tables de poses, et des stubs 68000 sa propre copie des séquences d'animation. Tout tient
  dans la place des anciens graphismes de moto et de pilote.
- Fait : les 9 courses de Wacky Races (Arkansas, Hawaii, Alaska, Missouri, New York, Michigan,
  Oregon, Nevada, Mississippi) remplacent les 8 circuits de Super Burnout, avec un 9e
  emplacement de circuit en plus. Chaque course garde les virages Game Boy avec leur force
  (`tools/gbtracks.py` lit les listes de segments des courses ; `patches/20_tracks.py` en fait
  des données de circuit Super Burnout : longueur du tour, virages, route plate) ; chaque
  emplacement emprunte encore quelques données d'un circuit Super Burnout (le 9e celles
  d'Allemagne), comme ses routines de circuit. La carte du HUD et les objets du bord de route
  suivent les nouveaux tracés. Les courses Game Boy ne sont pas de vrais circuits fermés : les
  virages à gauche et à droite sont ajustés de quelques pour cent pour que le tour se referme,
  et la carte du HUD montre un tracé sinueux.
- Fait : les objets du bord de route Game Boy (arbres, rochers, panneaux, huttes...) avec leurs
  couleurs, placés comme sur Game Boy (`tools/gbobjects.py` mesure chaque motif de bord de
  route dans le jeu Game Boy ; `patches/20_tracks.py` les place). Comme sur Game Boy, ils sont
  hors d'atteinte.
- Fait : le panorama Game Boy de chaque course (ciel, nuages, montagnes, décor) comme horizon,
  avec ses propres couleurs, jusqu'à la route (la ville éclairée de New York, le village du
  Mississippi... ; `tools/gbscenery.py` capture les panoramas) ; au sommet des côtes ses
  couleurs du bas descendent jusqu'à la route, comme le panorama Game Boy qui descend avec elle.
- Fait : couleurs du sol et route Game Boy : le sol reprend les bandes de couleur de chaque
  course Game Boy (une couleur par ligne d'écran), la route prend les couleurs de la route Game
  Boy et sa texture (pierres, terre, glace, cultures, asphalte de nuit avec sa ligne centrale...),
  « dépliée » depuis l'écran Game Boy dans les lignes de route de Super Burnout, et qui défile
  avec la voiture. Plus de vibreurs, de lignes de bord ni de damier de départ. La route change de
  couleur comme sur Game Boy (portions de terre d'Arkansas, sable d'Hawaii, bandes de glace
  d'Alaska... : `tools/gbroadpal.py` mesure les palettes de route Game Boy le long de chaque
  course), et les collines Game Boy sont de vraies pentes (`tools/gbhills.py`). Nuit de New York
  et brouillard du Michigan : comme sur Game Boy, la route, le sol et les objets du bord de route
  se fondent dans le noir / le blanc avec la distance.
- Fait : les voitures restent sur la route, comme sur Game Boy (plus de conduite dans l'herbe,
  pas de ralentissement au bord ; sur Game Boy aussi, les objets du bord de route sont hors
  d'atteinte).
- Les menus Game Boy, refaits en natif (`patches/30_menu.py`, `src/gbmenu.s`, capturés par
  `tools/gbmenus.py`) : logos et crédits, intro animée, panneau des langues (6 langues), titre
  avec route animée, les 4 modes et Options (son panneau tombe comme sur Game Boy), choix du pilote animé (décor et description qui
  défilent, transitions), choix du défi ou du circuit (Diabolo tire le panneau suivant, les défis
  montrent tour à tour les images de leurs courses), carte de la course (en fondu depuis le
  blanc), puis, comme sur Game Boy, du blanc, le motif Wacky Races en fondu qui glisse ensuite
  vers la droite sur la course, puis la course avec la
  voiture et le circuit choisis. Les 8 pilotes Game
  Boy, Red Max compris ; comme sur Game Boy, Dick Dastardly, Peter Perfect, l'Army Surplus Special
  et Red Max sont verrouillés au départ (silhouettes, un texte dit quelle victoire à la CRAZY CUP
  les débloque ; on ne peut pas les choisir avant : voir le podium plus bas).
- L'Arcade enchaîne les 3 courses du défi. Le HUD de course est celui du Game Boy
  (`tools/gbhud.py`, `patches/40_hud.py`, `src/hud.s`) : portrait (son visage selon la place,
  secoué quand on est touché), BONUS, anneau LAP
  (progression de la course), POS, compte à rebours TIME (valeurs de départ du Game Boy par
  circuit et difficulté, +65 s par tour) et vitesse en km/h ou mph.
- Objets sur la route (`patches/20_tracks.py`, `patches/50_road.py`, `src/road.s`) : les bonus W,
  pyramides bonus, véhicule garé, buissons, poteaux de pont et tremplins du Game Boy, lus dans la
  ROM Game Boy, sur la route aux mêmes endroits (tous les objets, ceux du bord aussi, sont
  désormais aussi près de la route et à la même taille par rapport aux voitures que sur Game Boy ;
  le joueur part dernier comme en Arcade sur Game Boy ; la perspective est celle du Game Boy : la
  vue porte aussi loin, environ un segment de parcours, et les objets ont à chaque distance la
  taille du Game Boy).
  Les toucher a l'effet du Game Boy : un W
  disparaît et lance la roulette des objets, une pyramide ou un véhicule fait
  exploser la voiture (l'Ant Hill Mob prend les pyramides comme bonus), buissons et poteaux
  l'arrêtent. Les tremplins font sauter la voiture (à partir d'une vitesse minimale ; petit saut
  si elle est lente), par-dessus la rivière du Mississippi et la lave d'Hawaii.
- Surfaces spéciales du Game Boy, affichées et avec leurs règles : ponts et passages à niveau
  du Nevada (vitesse limitée), rivière du Mississippi (on la traverse au ralenti sans sauter),
  lave d'Hawaii (explosion sans saut ni bouclier), glace d'Alaska (la voiture glisse). Elles sont
  placées exactement comme sur le Game Boy, et la route comme le sol s'y fondent sur les rives
  comme sur le Game Boy.
- Objets à utiliser : un W lance la roulette du Game Boy dans la case BONUS, puis **C** utilise
  l'objet : turbo (un gros ou trois petits), trois projectiles à tête chercheuse qui arrêtent
  l'adversaire atteint (deux sortes), le bouclier W (avec turbo, les couleurs de la voiture
  passent au bleu et reviennent), le bouclier fantôme (la voiture clignote) ou l'éclair (des
  éclairs frappent autour de la voiture aux places et moments du Game Boy, le rival à l'écran
  touché). Comme sur Game Boy, une voiture qui explose montre l'explosion, puis
  son épave sur la route, puis redevient normale ; un adversaire touché (projectile ou éclair)
  montre un nuage de poussière, puis son épave.
- Adversaires comme sur Game Boy (`tools/gbpack.py`) : personne ne les pilote, un convoi des 7
  voitures le fait, à écart fixe, à la vitesse de la liste d'allure Game Boy de chaque course
  (selon la difficulté), ralenti quand il est loin devant vous et ramené quand il est loin
  derrière ; votre place est le nombre de voitures devant, et seul le rival (la première voiture
  devant, si elle est proche) est affiché ; il apparaît de l'autre côté de la route et se
  rabat vers vous quand il est proche (environ 40 images, puis il se repose un moment, moins
  longtemps en KAMIKAZE). Toucher le rival (projectile ou éclair) arrête tout le
  convoi environ 2 s.
- Collisions avec le rival comme sur Game Boy : la voiture la plus légère (chaque pilote a son
  poids Game Boy ; avec le bouclier W, toujours le rival) est projetée de côté avec un saut ;
  projetée, votre voiture s'arrête et rebondit environ 1 s, inclinée. Les collisions entre véhicules de
  Super Burnout sont coupées.
- Tirs adverses, comme sur Game Boy (pas en Time Trial) : le pilote juste devant laisse sur la
  route une flaque d'huile (vous étourdit environ 2 s : la voiture zigzague) ou une bombe (fait
  exploser la voiture) ; la fréquence dépend de ce pilote et de la difficulté. Les
  boucliers protègent.
- Le départ est celui du Game Boy : pas de survol de caméra, pas de voix « ready, set, go », les
  3, 2, 1 et le drapeau du Game Boy (`tools/gbcount.py`), et la voiture part tout de suite (pas de
  burnout, pas de pose sur la ligne).
- Règles du Game Boy : l'Arcade se court sur ses 9 parcours Game Boy (avec deux CHECK POINT,
  +65 s chacun), les autres modes sur les leurs ; une course est un seul passage du parcours au
  rythme du Game Boy (~3 min) ; TIME à 0 fait perdre la course ; les places 1 à 3 mènent à la
  course suivante du défi, sinon la carte du circuit propose A = recommencer, B = quitter.
- Après une course Arcade, le podium du Game Boy (`tools/gbpodium.py`) : les trois premiers et
  les textes du Game Boy dans la langue choisie, tapés dans sa boîte (votre place, défi suivant,
  « Try again? A=Retry / B=Quit », coupes gagnées). Gagner FUN et SUPER débloque la coupe
  CRAZY ; gagner CRAZY avec Slag, Penelope, Ruffcut ou l'Ant Hill Mob débloque un pilote, puis
  l'écran PASSWORD du Game Boy (le panneau de Muttley : le mot de passe des pilotes débloqués,
  aussi quand la coupe CRAZY est annoncée) ; gagner CRAZY joue la fin du Game Boy (le texte
  défilant de votre pilote dans la langue choisie, `tools/gbending.py`), le générique (A le passe)
  et THE END, puis le titre ; après une autre coupe, retour au choix du défi.
  Temps écoulé : le panneau « TIME OVER / RETRY ? » du Game Boy à la place (A = oui, B = non),
  après le volet du Game Boy vers le blanc, et qui tombe sur la voiture de Dastardly comme sur le
  Game Boy.
- L'Endurance suit les règles du Game Boy : ses 9 circuits propres à la suite, six CHECK POINT
  chacun ; à chaque CHECK POINT et à l'arrivée le dernier est éliminé (POS affiche place /
  coureurs restants, pas de TIME) ; rester le dernier en course mène au circuit suivant, sinon
  le panneau « RETRY ? » du Game Boy (qui tombe sur la voiture de Dastardly) propose A =
  recommencer, B = quitter. Gagner le neuvième circuit joue la fin, le générique et THE END
  (comme gagner CRAZY).
- Le Championship suit les règles du Game Boy : 9 circuits à la suite (les routes du Time Trial
  avec leurs propres bonus), des points selon la place (100, 80, 60, 40, 30, 20, 10), après
  chaque course le podium avec vos points et les scores des huit pilotes, après la neuvième
  votre classement final ; premier du classement : la fin, comme en Endurance.
- Le Time Trial suit les règles du Game Boy : seul, le chrono monte (MM:SS), chaque bonus W donne
  un petit turbo ; à l'arrivée le podium donne votre temps et les bonus Turbo ramassés, un
  meilleur temps devient le record du circuit (affiché à la sélection), puis retour à la
  sélection du circuit.
- Musique : chaque circuit joue sa musique Game Boy avec les jingles de course (départ, CHECK
  POINT, boucliers, élimination, temps écoulé, arrivée), et les menus aussi (intro, langue, titre, options, choix
  du pilote et du circuit, carte du circuit, podium, mot de passe, fin, THE END) ; jouées par le pilote son du Game Boy
  lui-même, traduit en 68000 (`tools/ghx68.py`, depuis les partitions Game Boy ;
  `tools/ghxtest.py` le compare au Game Boy), à travers le mixeur de Super Burnout avec les
  formes d'onde du Game Boy. Les bruitages de Super Burnout (moteurs de moto, dérapages, chocs) et ses voix
  (« best time »...) sont coupés ; en course, les bruitages du Game Boy jouent comme sur
  Game Boy (moteur, décompte, roulette, objets, explosions, tremplin, obstacles, chocs avec
  les autres pilotes, projectiles qui touchent, tirs adverses, étourdissement). Contrairement
  au Game Boy, le moteur continue pendant le son de la roulette (il a sa propre voix du mixeur).

### Compilation

Prérequis :
- Python 3 avec Pillow, PyBoy et capstone (`pip install pillow pyboy capstone`),
- JagStudio, pour `rmac` (`JAGSTUDIO` = son dossier, par défaut `D:\source_codes\jagstudio`),
- les ROM d'origine, dans le dossier parent :
  - *Super Burnout (World).j64* (SHA-1 `9a58bc0c8843fd00a2871c01b91fec206408bf80`, ou
    `BURNOUT_ROM`),
  - *Wacky Races (Europe) (En,Fr,De,Es,It,Nl).gbc* (SHA-1
    `dba18064c886cebe4c4be80f941622f377adab98`).

```
python build.py            # build/wacky.j64 (6 Mo : tout l'espace cartouche de la Jaguar), copiée dans ../output
python build.py --allraw   # range aussi les modules inchangés non compressés (test, chargement rapide)
```

La première compilation joue le jeu Game Boy dans PyBoy pour extraire les 8 voitures et les
autres éléments Game Boy (plusieurs minutes ; un élément est refait quand son outil dans
`tools/` est plus récent). La ROM est copiée dans `../output` sous le nom
`Wacky Races (Jaguar - Burnout engine).j64`.

### Outils et tests

- `tools/rdis68.py` (désassembleur 68000 récursif), `tools/drisc.py` (désassembleur GPU/DSP),
  `tools/oplist.py` (parcourt une liste de l'Object Processor dans un dump mémoire).
- `tools/jag.py` : client pour JagMCP, un émulateur Jaguar fidèle au cycle près, pilotable.
  `test/race.py ROM DOSSIER 300,600 --keys "100:b,420:b+left"` démarre une ROM, lance la
  première course et prend des captures ; `test/watch.py` s'arrête sur des accès mémoire ;
  `test/opsample.py` relève la liste d'objets pendant les virages.
- `test/arcade_check.py [champ|race2]` : vérification automatique dans Virtual Jaguar après chaque
  compilation (~1 min) : une course ARCADE (compte à rebours, objet ramassé, résultat), ou avec
  `champ` une course CHAMPIONSHIP (résultat, points des 8 places), ou avec `race2` la 2e course
  ARCADE (chaque objet sur la route présent une seule fois, ~2 min).
- `tools/shadetest.py` : contrôle l'ombrage de la route de New York / Michigan (`shade` de `src/road.s`) dans
  un émulateur 68000 (demande `unicorn`), après `build.py` (~40 s).
- La ROM tourne aussi dans jagemu, un émulateur qui respecte les temps de la console et peut démarrer
  avec une RAM aléatoire (`jagrun --dirty-start 7`) : il montre les trames en retard et les
  variables non initialisées que Virtual Jaguar cache. Elle tourne aussi dans JagMCP (fidèle au
  cycle près, PAL, ~5 trames/s) : menus, ARCADE et TIME TRIAL vérifiés.

### Mentions légales

**Aucune ROM n'est fournie.** Il faut vos propres copies de *Super Burnout* pour Atari Jaguar
et de *Wacky Races (Europe) (En,Fr,De,Es,It,Nl)* pour Game Boy Color. La ROM construite à
partir d'elles contient les données des deux jeux : ne la diffusez pas. Super Burnout, Wacky
Races et les jeux d'origine appartiennent à leurs détenteurs respectifs. Ce projet n'a aucun
lien avec eux. Le code de ce dépôt est dans le domaine public (voir [LICENSE](LICENSE)).
