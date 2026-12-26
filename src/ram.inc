; RAM shared by hud.s, road.s and gbmenu.s (.include "ram.inc"): each address defined once, here.
HB	equ	$160000			; hud.s: bitmap 160x48 (free race RAM up to the song at $168ca6)
SIG	equ	HB+7680			; hud.s: 'HU' racer unit of the static part drawn (its variables follow)
TIMEV	equ	SIG+6			; hud.s: TIME shown (TIME TRIAL: the clock, frozen at the line)
TLEFT	equ	SIG+12			; hud.s: TIME left (s)
CDF	equ	SIG+26			; .w hud.s: countdown frame (>= NCD: none; gbmenu sets $7fff)
STW	equ	SIG+30			; .w hud.s: start wipe frame (STWOFF: over; gbmenu's go clears it)
STWOFF	equ	$7fff
RVARS	equ	$161e20			; road.s VARS (after hud.s's)
TOUT	equ	RVARS+36		; .w road.s: frames since the race was lost (TIME 0 / ENDURANCE out)
WIPEN	equ	228			; then the GB's wipe (hud.s), these frames, then the race is left
					; (= build/gbmenu/wipe.json, tools/gbmenus.py wipe: 40_hud.py asserts)
ESPD	equ	RVARS+176		; .w road.s engsp: the GB speed (C1D3) the engine's pitch follows (music.s)
BV	equ	RVARS+14	; .w road.s: turbo bonus (GB C1D1; music.s: the engine's pitch)
HELD	equ	RVARS+6		; .w item held / shown by the roulette (GB C529), 0 = none
LEFT	equ	RVARS+68		; .w ENDURANCE: racers left (GB C52C: 8)
EPOS	equ	RVARS+72		; .w ENDURANCE: the player's place among the racers left (GB C52B), 0 before the line
TTF	equ	RVARS+78		; .l VBlanks since the start (hud.s TIME TRIAL clock; Burnout's race
					; clock does not run in its mode 3), frozen once RESULT is set
CLOCK	equ	$f1bb68			; Burnout's race clock (1/100 s), 0 until the start
RESULT	equ	$2154			; .w road.s: race result for gbmenu: place 1-8, $ff TIME out, 0 = racing
SPK	equ	69			; road.s: speed units per GB unit x 10 (music.s: the GB engine's pitch)
RPOS	equ	$2156			; .w the player's place at the end of the race (gbmenu podium)
TTTIME	equ	$2158			; .w TIME TRIAL: the time at the line (GB seconds, gbmenu podium / record)
TTPICK	equ	$215a			; .w TIME TRIAL: Turbo bonuses picked up (GB CB22)
TOP3	equ	$2160			; 8 bytes: GB ids of the racers by place (gbmenu podium: 3 first, points)
MUSV	equ	$2124			; .l menu music, called by gbmenu's ISR (set by music.s menuin; $2100-$2123
					; = track 8, src/track9.s)
MSONG	equ	$2128			; .w menu tune to play (GB bank $21 song, -1 = silent; gbmenu)
MMV	equ	$21a0			; 26 bytes: menu music state (music.s)
RMV	equ	$484f8			; 52 bytes: race music state (music.s; the end of 10_cars' area, zero in
					; the race module image: 60_music.py)
RGHX	equ	$482f8			; 512 bytes: race GB sound driver's RAM (music.s, src/gbapu.s; under RMV,
					; out of 10_cars' area)
MGHX	equ	$146800			; 512 bytes: menus' GB sound driver's RAM (between gbmenu's VARS and SPRS)
MSFXV	equ	$146700			; 20 bytes: music.s's menu effect playing (as SFXV)
MSFXQ	equ	$146714			; .w menu effect to play: $100 + GB bank $21 effect id (gbmenu, music.s clears it)
JING	equ	RMV+44			; .w race jingle to play (GB bank $20 song; road.s, music.s clears it)
SFXQ	equ	RMV+50			; .w race effect to play: $100 + GB effect id (road.s, music.s clears it)
HURT	equ	RVARS+170		; .w road.s: the player hit (GB C52F $78 x 2: frames, hud.s face counts it down)
SFXV	equ	RVARS+96		; 20 bytes: music.s's effect playing (.l stream, 4 x .l channels)
SHKIND	equ	RVARS+120		; .w road.s: the shield's item while SHIELD runs: 11 W, 12 ghost
BOLTV	equ	RVARS+122		; .w road.s: the lightning's bolt (GB 01:469a value: - small, + big;
					; 1 centre, 2 left, 3 right), 0 none: hud.s draws it (road.s BOLTN
					; a frame late: the car's hiding shows a VBlank after hud's objects)
BOLTN	equ	RVARS+124		; .w road.s: the bolt of this frame (vdesc hides the car)
