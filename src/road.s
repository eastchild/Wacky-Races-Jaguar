; GB road objects and items (patches/50_road.py; objects drawn by 20_tracks.py). Runs every race
; frame before the HUD (jmp from $c268, then jmp NEXT = hud.s); paused: only drawn (vdesc, xclut).
; Road objects: each object of the slot's table (ROADS[$2052]: 8-byte entries, entry $ffff ends) is
; tested once, when the player's entry (+$24 >> 5) reaches it: hit if |g + x| < half, g = the
; player's lateral in GB units (-+$28 * 88 / EDGE, GB C1E6). Effects (GB 01:5137 handlers): 1 W and
; 2 pyramid with the Ant Hill Mob (GB racer id 5): the object disappears (BLANK type) and, with no
; item, the roulette starts; 2 pyramid, 3 parked vehicle: explosion = Burnout's crash ($d4b6, speed
; test skipped as the GB's 0:0e75; the pyramid vanishes for everyone); 4 bushes, 7/8 bridge posts: speed 0. Nothing during a crash
; (+$6e); 2-4, 7, 8 nothing under a shield. New lap: hidden objects back.
; Items (GB 01:53fc roulette, 01:545d uses): ROUL = C1F1 (1..127 rolling: icon HELD = ITEMS[GB id]
; [RIDX], RIDX + 1 every 16 frames; $80 = ready), fire (FIRECOL pad column, bit 1, new press) uses
; HELD: 1 turbo 255 frames + jingle 8, 2-4 turbo 64 frames (3 uses), 5-7 / 8-10 projectile (3 uses), 11 W shield
; 416 + turbo (the car's colours cycle to blue: xclut), 12 ghost shield 352 (the car shown every
; other frame: vdesc), 13 lightning: opponents stopped 120 frames and hit (zap), bolts (hud.s). Turbo (GB C1D0 timer, C1D1 bonus then
; -4 per frame): the player moves BV * 7 / 64 more position units per frame (GB: +255 on ~472 =
; +54%). Projectile: 60 frames, 2 entries per frame ahead of the player, homing on the rival (pack; lateral
; step 3 GB units), hit = that racer's crash; drawn by the objects file's missile entry (first in the
; file, brought back to the start before the line, moved in sorted order: objects it moved forward past
; sit 6 bytes lower).
; Tables are per course: slot + 9 x set (sidx). Kind 5 CHECK POINT: TIME +65; ENDURANCE: elim.
; GB surfaces (01:63b1, player only: the GB's opponents are a convoy, see pack) and
; the ramp jump (01:538e, kind 9): see surf / ramp. Speeds: GB unit x SPK (Burnout's full ~3370 = the
; GB's ~488). Opponents' shots: see eshot (drawn by the missile entry while no missile flies).
; Symbols: ROADS ROADE (their end marks) ITEMS OBJS BLANK EDGE8 NEXT MISST FIRECOL MXOFF CAR SURFS JUMPS J1 J2 DLIST
; XCLUT HCRASH PBPOSE ENGT BOLTT PACKS DEPTHS TRACK GROUNDRAM.
	.68000
	.include	"ram.inc"
	.org	0
VARS	equ	RVARS			; after hud.s's (free race RAM); +6 HELD, +14 BV, +68 LEFT, +72 EPOS, +78 TTF: ram.inc
PTR	equ	VARS			; .l next table entry
LASTE	equ	VARS+4			; .w player's entry (+ HLEAD) at the last frame
; GB contacts (01:50dd) happen at distance $70-$77, 8 GB steps before an object passes the car ($78:
; the entry e 20_tracks.py gives it): tested at the player's entry + 8 x 0.85 entries (was at e: a
; W went on under the car before it vanished)
HLEAD	equ	7
ROUL	equ	VARS+8			; .w GB C1F1
RIDX	equ	VARS+10			; .w GB C1F2
BOOST	equ	VARS+12			; .w turbo frames (GB C1D0)
SHIELD	equ	VARS+16			; .w shield frames (GB C1F3 / C1F4)
FREEZE	equ	VARS+18			; .w opponents stopped (GB C1FB)
MT	equ	VARS+20			; .w projectile frames left (0 = none)
MK	equ	VARS+22			; .w projectile kind 0 / 1
MPOS	equ	VARS+24			; .l projectile position (racer +$24 units)
MX	equ	VARS+28			; .l projectile lateral (racer +$28 units)
MOFF	equ	VARS+32			; .w missile entry offset in the objects file
PAD	equ	VARS+34			; .w fire button at the last frame
JT	equ	VARS+40			; .w jumping (GB C534), 0 = on the ground
JP	equ	VARS+42			; .l jump profile: next byte (GB C535)
JVX	equ	VARS+46			; .l lateral move per frame frozen at take-off (GB C537)
PREVX	equ	VARS+50			; .l the player's +$28 at the last frame
LASTSP	equ	VARS+54			; .l the player's speed at the last frame
VXS	equ	VARS+58			; .l lateral move per frame on a slippery surface
LAVAF	equ	VARS+62			; .w exploded on this lava flow (GB C533)
JUMPH	equ	VARS+64			; .w the car sprite's height above the road (px)
SFRM	equ	VARS+66			; .w frame counter (bridge shake)
OUTM	equ	VARS+70			; .w ENDURANCE: bit k = racer k eliminated (parked behind, stopped)
EOUT	equ	VARS+74			; .w ENDURANCE: the player eliminated (GB C52D = $fe)
LASTK	equ	VARS+76			; .w ENDURANCE: the last racer left (eliminated at the next CHECK POINT)
FEND	equ	VARS+82			; .w frames since the line (up to FDEC), then the wipe (TOUT)
FDEC	equ	117			; GB: the wipe starts 118 frames after the line (PyBoy, gb_prefinish)
FDV	equ	4*SPK/10		; GB: -4 per frame after the line (148 km/h -> 0 in ~120 frames)
ESK	equ	VARS+84			; .w opponent's shot on the road: 0 none, 1 oil slick, -1 bomb (GB C522)
EAIM	equ	VARS+86			; .w the rival's aim frames (GB C519)
ECD	equ	VARS+88			; .w shot cooldown (GB C51A)
STUN	equ	VARS+90			; .w stunned frames left (GB C525)
ESP	equ	VARS+92			; .l the shot's position (racer +$24 units)
EX	equ	VARS+116		; .l the shot's lateral (racer +$28 units)
PK	equ	VARS+126		; .l the convoy's rearmost car: GB steps << 8 (GB C50C-C50E)
PV	equ	VARS+130		; .w its speed, 1/256 step per frame (GB C50A)
PPTR	equ	VARS+132		; .w its pacing entry: byte offset in the list (GB C506)
PCNT	equ	VARS+134		; .w frames in that entry (GB C508)
HITT	equ	VARS+136		; .w frames the rival's hit stops the convoy (GB C518)
RIV	equ	VARS+138		; .w the rival: racer 1-7, 0 = none (GB C516)
RX	equ	VARS+140		; .l its lateral (GB C517)
S0	equ	VARS+144		; .l the player's GB step at the start (his distance / 27.2: the grid)
PS	equ	VARS+148		; .w the player's GB step from the start (GB C1DC)
PPL	equ	VARS+150		; .w his place in the convoy (GB C52B)
PSL	equ	VARS+152		; 7 bytes: the racer of convoy slot 0 (the front) .. 6 (GB C50F)
RB	equ	VARS+160		; .w the rival shoved: frame 1-$17 | $80 = to the right, 0 = no (GB C51F)
PB	equ	VARS+162		; .w the player bouncing: 1 to the right, -1 to the left, 0 = no (GB C526)
PBI	equ	VARS+164		; .w frames since his bounce (GB C527)
RH	equ	VARS+166		; .w the rival's hop (px), vdesc
RGAP	equ	VARS+168		; .w the rival's lead on the player, GB steps (GB $77 - FF8A), -1 = none
RCD	equ	VARS+172		; .w the rival's rest between two pursuits (GB C51D; HURT is +170)
RCN	equ	VARS+174		; .w its pursuit frames (GB C51C)
ESURF	equ	VARS+178		; .w surf -> engsp: 0 road, 1 river, 2 ice (GB C1E0 / 2), 3 bridge (capped)
SREF	equ	VARS+180		; .w engsp: Burnout's top speed reached since the line (the pitch's cap)
					; (+184 .. +187: late.s)
GU	equ	EDGE8*256/88		; a GB lateral unit in racer +$28 units (20_tracks.py EDGE)
GSTEP	equ	27			; position units per GB step (20_tracks.py STEP 0.85 entries)
STV	equ	640			; lateral move per frame at full steering (measured at full speed)
PARK	equ	256*32			; ENDURANCE: eliminated racers sit 256 entries behind the player
JMIN	equ	$40*SPK/10		; ramp: no jump below
BIG	equ	$140*SPK/10		; ramp: the full jump from; bridges: the speed cap
RCAP	equ	$80*SPK/10		; river: the speed cap
RDEC	equ	8*SPK/10		; river: deceleration per frame above its cap (GB 01:4689)
BDEC	equ	2*SPK/10		; bridge: the same (GB 01:468f)
; (the missile sits at the car's x since 10_cars draws the cars centred: before, they were ~50 px
; right of their place and an offset MCAR = 119 object units made up for it)
MLEAD	equ	4*32			; the missile starts 4 entries past the car (see mdraw)
MDRAW	equ	VARS+38			; .w the missile entry is to be updated (mdraw)
POSN	equ	$6e4c2			; Burnout's player position 1-8 (90_racers.py)
R0	equ	RBASE			; racer 0 (player; RBASE: 90_racers.py); racers 1-7 follow, $a4 bytes each
LAP	equ	RBASE+$66		; player (racer 0; RBASE: 90_racers.py) +$66: lap, -1 before the line, then 0..
DIST	equ	RBASE+$24		; +$24: distance in the lap (lap length $20c4)
SPEED	equ	RBASE+$0c		; +$0c
XLAT	equ	RBASE+$28
CRASH	equ	RBASE+$6e		; crash timer

	bra.w	road			; +0: every race frame (from $c268)
	bra.w	mdraw			; +4: VBlank ISR start, GPU idle (from $8b1e, 50_road.py)
road:	movem.l	d0-d7/a0-a6,-(sp)
	tst.w	$c1ab0			; paused (Burnout's flag): the race stands still (opponents, items), drawn as it is
	bne	.out
	move.w	STW,d0			; the start wipe (hud.s) past its first frames: all stands still, set up;
	cmp.w	#8,d0			; the frame is full enough with it (over 1/60 s: the picture jumped)
	bcs.s	.on
	cmp.w	#STWOFF,d0
	bne	.out
	tst.w	TOUT			; the end's wipe: all stands still too (over 1/60 s, the picture jumped and
	beq.s	.on			; the main program, starved, never left the race)
	move.w	#-1,$c1b20		; Burnout's racers off, as before the start
	clr.w	BOLTV
	bsr	rules
	bra	.out
.on:	bsr	shade			; (here, not in mdraw: less VBlank work before the GPU restart; the GPU
					; reads one frame's shading or the next's, ~2 entries apart: no seam)
	move.w	BOLTN,BOLTV		; (items sets BOLTN)
	clr.w	BOLTN
	bsr	pack
	bsr	sidx
	lsl.w	#2,d0
	lea	ROADE,a0
	movea.l	(a0,d0.w),a2		; the end mark of this slot's table
	lea	ROADS,a0
	movea.l	(a0,d0.w),a0		; this slot's table
	bsr	finish
	move.l	DIST,d1
	lsr.l	#5,d1			; player's entry
	addq.w	#HLEAD,d1		; + the GB's contact lead (objects reached HLEAD entries before e)
	tst.w	LAP
	bpl	.run
	tst.w	RESULT			; the race left (racers reset): TOUT kept (hud.s: the wipe, white)
	bne	.skip
	lea	HELD,a1			; before the line: items off, missile entry back to the file's start, no jump
	moveq	#(MOFF-HELD)/2-1,d2	; MOFF never written here (mdraw, the VBlank ISR, owns it: a copy written
.clr:	clr.w	(a1)+			; back raced it); a reset to 0 left the entry where a stale MDRAW of the
	dbra	d2,.clr			; previous race had moved it during the load, and restore gave it the type
	addq.l	#2,a1			; of the object at its place: Missouri's 4th W, user 2026-12-19
	moveq	#(HELD+72-MOFF-2)/2-1,d2
.clr2:	clr.w	(a1)+
	dbra	d2,.clr2
	tst.w	MOFF			; mdraw: back to the start, only when away from it (running mdraw every
	beq.s	.home			; VBlank before the line made the road shake as the race was uncovered)
	move.w	#1,MDRAW
.home:
	move.w	#8,LEFT
	clr.w	TTPICK
	clr.w	FEND
	clr.l	ESK			; and EAIM
	clr.w	STUN
	clr.w	HURT
	clr.l	RB			; and PB
	clr.l	PBI			; and RH
	bsr	ecd
	move.w	ECD,RCD			; (GB: C51D = C51A at the start, PyBoy)
	clr.w	RCN
	clr.w	SREF
	clr.w	ESURF			; the engine's GB speed runs from the start, not the line (the grid
	move.w	d1,-(sp)		; is ~200 frames behind it): 0 until then (Burnout's speed 0)
	bsr	engsp
	move.w	(sp)+,d1		; (the player's entry: .skip)
	move.l	XLAT,PREVX
	move.l	SPEED,LASTSP
.skip:	move.l	a0,d2			; next = first entry past the player: from the end (the grid is there;
	movea.l	a2,a0			; from the start: 0.8 ms a frame)
.sk:	cmpa.l	d2,a0
	beq.s	.set
	cmp.w	-8(a0),d1
	bcc.s	.set
	subq.l	#8,a0
	bra.s	.sk
.run:	move.w	#1,MDRAW		; mdraw: the missile entry follows the car / the shot
	move.w	LASTE,d2
	sub.w	d1,d2
	cmp.w	#1000,d2
	ble.s	.go
	bsr	restore			; back over the line: a new lap
	bra.s	.set
.go:	movea.l	PTR,a0
.next:	cmp.w	(a0),d1
	bcs.s	.set
	bsr	hit
	addq.l	#8,a0
	bra.s	.next
.set:	move.l	a0,PTR
	move.w	d1,LASTE
	tst.w	LAP
	bmi.s	.out
	bsr	items
	bsr	eshot
	cmp.w	#2,$2152.w
	bne.s	.ne
	bsr	eprog
.ne:	bsr	rules
	bsr	surf
	bsr	bump
	bsr	engsp
.out:	bsr	vdesc
	moveq	#-1,d0			; the W shield's colours: GB C1F4 & 15 (C1F4 = SHIELD / 2)
	tst.w	SHIELD
	beq.s	.xw
	cmpi.w	#11,SHKIND
	bne.s	.xw
	move.w	SHIELD,d0
	lsr.w	#1,d0
	andi.w	#15,d0
.xw:	jsr	XCLUT			; 10_cars: explosion / cloud / W colours (src/carpal.s xclut)
	movem.l	(sp)+,d0-d7/a0-a6
	jmp	NEXT

; GB opponents (tools/gbpack.py): nobody drives, a convoy does (GB 01:58e1): 7 cars a course's gap
; apart, the rearmost at PK, moved by PV, which goes +-3 per frame towards the course's pacing list
; (by difficulty; slowed to $80 when too far ahead of the player, put back when too far behind,
; stopped while the rival is hit, slowing down after the race), from the start (CLOCK; before it,
; set up: GB 0:0c3f). Every frame (01:59ec): the player's place in it (PPL), the rival (RIV: the
; first car ahead, if within $78 steps: the only opponent shown, vdesc; it appears 48 GB units
; on the other side of the player's, as 01:5b33, then bump and eshot move it); the 7 racers'
; distances (+$66 / +$24: Burnout's place $d820, top3 and eprog read them), speeds and lateral (RX)
; follow it (Burnout's racer contacts are off, 50_road.py: only bump's).
; GB step s = distance s x 27.2 (20_tracks.py STEP 0.85 entries of 32), from the player's at the start.
pack:	tst.w	$6e4c0			; TIME TRIAL: alone
	beq	.e
	bsr	sidx
	lsl.w	#2,d0
	lea	PACKS,a0
	movea.l	(a0,d0.w),a0		; +0 gap, +2 ahead, +4 behind (steps), +6 last step of the list's
	lea	R0,a1			; first choices (GB CB54), +8 its 1st entry, +10 the list (offset),
	bsr	rtot			; +12 orders (8 GB ids, front first; CHAMPIONSHIP: 8 orders)
	move.l	d0,d1
	add.l	d1,d1
	add.l	d1,d1
	add.l	d0,d1
	divs	#136,d1			; distance x 5 / 136: GB steps
	ext.l	d1
	tst.l	CLOCK
	bne.s	.run
	move.l	d1,S0			; before the start: set up
	clr.w	PS
	move.l	#$20<<8,PK
	clr.l	PV			; and PPTR
	move.w	8(a0),PPTR
	clr.l	PCNT			; and HITT
	clr.w	RIV
	moveq	#0,d3
	cmpi.w	#12+8,10(a0)
	beq.s	.o1
	move.w	$6.w,d3			; CHAMPIONSHIP: an order at random (GB FFD3: $4 counts VBlanks)
	andi.w	#7,d3
	lsl.w	#3,d3
.o1:	lea	12(a0,d3.w),a1
	bsr	gbid
	lea	PSL,a2
	moveq	#7,d2
.od:	moveq	#0,d0
	move.b	(a1)+,d0
	cmp.w	d4,d0			; the player's GB id: not in it
	beq.s	.on
	neg.w	d0			; GB id -> car (1 - id) & 7 -> racer: racer 0 drives car $214e,
	addq.w	#1,d0			; racer $214e car 0, racer k car k
	andi.w	#7,d0
	bne.s	.ok
	move.w	$214e.w,d0
.ok:	move.b	d0,(a2)+
.on:	dbra	d2,.od
	bra	.pos
.run:	sub.l	S0,d1
	move.w	d1,PS
	tst.w	HITT
	beq.s	.pace
	subq.w	#1,HITT
	bra	.pos
.pace:	movea.l	a0,a1
	adda.w	10(a0),a1		; the list: (frames, speed), ($ffff, 2 x (frames, speed)), (0, jump)
	move.w	PPTR,d1
	move.w	PCNT,d2
	addq.w	#1,d2
	cmp.w	(a1,d1.w),d2
	bls.s	.in
	addq.w	#4,d1			; the next entry (from a first choice: its second, as the GB's)
	moveq	#0,d2
	tst.w	(a1,d1.w)
	bne.s	.cd
	move.w	2(a1,d1.w),d1		; a jump (its target is not a choice)
	bra.s	.in
.cd:	cmpi.w	#$ffff,(a1,d1.w)
	bne.s	.in
	addq.w	#2,d1			; a choice: the first when 1st or 2nd and not past the step
	cmpi.w	#3,PPL
	bcc.s	.alt
	move.w	PS,d3
	cmp.w	6(a0),d3
	ble.s	.in
.alt:	addq.w	#4,d1
.in:	move.w	d1,PPTR
	move.w	d2,PCNT
	move.w	2(a1,d1.w),d3		; the speed to reach
	move.w	$204a.w,d2		; BABY -$40, KAMIKAZE +$10
	bne.s	.k
	subi.w	#$40,d3
.k:	cmpi.w	#2,d2
	bne.s	.df
	addi.w	#$10,d3
.df:	move.w	PV,d2
	tst.w	RESULT			; the race over: down by 4 to 0 (GB C52D $ff)
	beq.s	.cmp
	subq.w	#4,d2
	bpl.s	.v
	moveq	#0,d2
	bra.s	.v
.cmp:	cmp.w	d3,d2
	bcs.s	.up
	subq.w	#3,d2
	bra.s	.v
.up:	addq.w	#3,d2
.v:	move.w	d2,PV
	moveq	#0,d3
	move.w	d2,d3
	add.l	d3,PK
	cmpi.l	#$7000<<8,PK
	bls.s	.cap
	move.l	#$7000<<8,PK
.cap:	move.l	PK,d2
	asr.l	#8,d2
	move.w	PS,d3
	ext.l	d3
	sub.l	d2,d3			; the player's lead on the rearmost car
	bmi.s	.ah
	moveq	#0,d1
	move.w	4(a0),d1
	cmp.l	d1,d3
	ble.s	.pos
	move.w	PS,d2			; too far behind: put back
	ext.l	d2
	sub.l	d1,d2
	lsl.l	#8,d2
	move.b	PK+3,d2
	move.l	d2,PK
	bra.s	.pos
.ah:	neg.l	d3
	moveq	#0,d1
	move.w	2(a0),d1
	cmp.l	d1,d3
	ble.s	.pos
	move.w	#$80,PV			; too far ahead: slowed
.pos:	tst.w	RIV			; no rival: its side, the other of the player's (GB 01:5b33)
	bne.s	.sd
	move.l	#GU*48,d0
	tst.l	XLAT
	ble.s	.sx
	neg.l	d0
.sx:	move.l	d0,RX
.sd:	move.l	PK,d5			; the slots from the rearmost (6): d5 = its step << 8
	moveq	#6,d6
	moveq	#0,d4			; the rival found: its racer
	moveq	#-1,d3			; d3 >= 0: the first car ahead found
	lea	PSL,a2
.sl:	tst.w	d3
	bpl.s	.wr
	move.w	LEFT,d0			; ENDURANCE: the rearmost slots are out
	subq.w	#2,d0
	cmp.w	d0,d6
	bgt.s	.wr
	move.w	d6,d0
	addq.w	#2,d0
	move.w	d0,PPL
	move.l	d5,d0
	asr.l	#8,d0
	sub.w	PS,d0
	bmi.s	.wr
	move.w	d0,d3
	cmp.w	#$78,d0
	bge.s	.wr
	move.b	(a2,d6.w),d4
.wr:	moveq	#0,d0			; this slot's racer -> a1
	move.b	(a2,d6.w),d0
	mulu	#$a4,d0
	lea	R0,a1
	adda.l	d0,a1
	move.l	S0,d0
	asl.l	#8,d0
	add.l	d5,d0
	bsr	st2t
	bsr	setd
	moveq	#0,d0
	move.w	PV,d0
	mulu	#SPK,d0
	divu	#10,d0
	andi.l	#$ffff,d0
	move.l	d0,$0c(a1)
	move.l	RX,$28(a1)		; (the others are hidden)
	moveq	#0,d0
	move.w	(a0),d0
	lsl.l	#8,d0
	add.l	d0,d5
	dbra	d6,.sl
	move.w	d3,RGAP
	bpl.s	.rv
	move.w	#1,PPL			; none ahead: first
.rv:	move.w	d4,RIV
	bne.s	.fz
	clr.w	HITT			; no rival: the convoy goes on (GB 01:5b40)
	rts
.fz:	tst.w	FREEZE			; the lightning: the rival hit, the convoy stopped (GB 01:5b6a)
	beq.s	.e
	mulu	#$a4,d4
	lea	R0,a3
	adda.l	d4,a3
	tst.w	HITT
	bne.s	.hz
	tst.w	$6e(a3)
	bne.s	.hz
	bsr	zap
.hz:	move.w	#126,HITT
	clr.w	PV
.e:	rts

; a1 = a racer -> d0 = its distance from the line (laps x the lap's length + distance)
rtot:	move.l	$24(a1),d0
	move.w	$66(a1),d2
.n:	tst.w	d2
	beq.s	.xx
	bmi.s	.m
	add.l	$20c4.w,d0
	subq.w	#1,d2
	bra.s	.n
.m:	sub.l	$20c4.w,d0
	addq.w	#1,d2
	bra.s	.n
.xx:	rts

; racer a1 at distance d0 from the line: its lap (+$66) and distance in it (+$24)
setd:	moveq	#0,d2
.n:	tst.l	d0
	bpl.s	.pp
	add.l	$20c4.w,d0
	subq.w	#1,d2
	bra.s	.n
.pp:	cmp.l	$20c4.w,d0
	blt.s	.xx
	sub.l	$20c4.w,d0
	addq.w	#1,d2
	bra.s	.pp
.xx:	move.w	d2,$66(a1)
	move.l	d0,$24(a1)
	rts

; d0 = GB steps << 8 -> distance: x 27.2 (27 + 1 / 5)
st2t:	move.l	d0,d1
	asr.l	#8,d1
	divs	#5,d1
	ext.l	d1
	move.l	d0,d2
	lsl.l	#5,d0
	sub.l	d2,d0
	add.l	d2,d2
	add.l	d2,d2
	sub.l	d2,d0
	asr.l	#8,d0
	add.l	d1,d0
	rts

; d0 = this course's index: slot ($2052) + 9 x the course set ($2152, gbmenu go: 0 TIME TRIAL,
; 1 ARCADE, 2 ENDURANCE, 3 CHAMPIONSHIP)
sidx:	move.w	$2152.w,d0
	mulu	#9,d0
	add.w	$2052.w,d0
	rts

; ENDURANCE (GB 01:5286 CHECK POINT, 01:52c4 FINISH): with more than one racer left, the player
; last = eliminated (EOUT), else the last racer left is (LASTK: parked by eprog)
elim:	move.w	LEFT,d0
	cmp.w	#1,d0
	bls.s	.e
	tst.w	EOUT
	bne.s	.e
	cmp.w	EPOS,d0
	bne.s	.o
	move.w	#1,EOUT
	rts
.o:	subq.w	#1,LEFT
	move.w	LASTK,d0
	bset	d0,OUTM+1
.e:	rts

; ENDURANCE, every frame: EPOS = 1 + the racers left ahead of the player, LASTK = the last of them
; (progress = lap x lap length + distance, as top3); eliminated racers sit PARK behind the player,
; stopped (out of sight, behind every racer left)
eprog:	move.l	$20c4.w,d1
	lsr.l	#5,d1
	lea	R0,a0
	bsr.s	.prog
	move.l	d0,d3
	moveq	#1,d6
	move.l	#$7fffffff,d5
	moveq	#1,d2
.r:	lea	$a4(a0),a0
	btst	d2,OUTM+1
	beq.s	.in
	move.w	LAP,$66(a0)
	move.l	DIST,d0
	sub.l	#PARK,d0
	bpl.s	.pk
	add.l	$20c4.w,d0
	subq.w	#1,$66(a0)
.pk:	move.l	d0,$24(a0)
	clr.l	$0c(a0)
	bra.s	.nx
.in:	bsr.s	.prog
	cmp.l	d3,d0
	ble.s	.bh
	addq.w	#1,d6
.bh:	cmp.l	d5,d0
	bge.s	.nx
	move.l	d0,d5
	move.w	d2,LASTK
.nx:	addq.w	#1,d2
	cmp.w	#8,d2
	bne.s	.r
	move.w	d6,EPOS
	rts
.prog:	move.w	$66(a0),d0
	muls	d1,d0
	move.l	$24(a0),d7
	asr.l	#5,d7
	add.l	d7,d0
	rts

; GB rules: the place when the race is over (one pass, $2058 = 1; ENDURANCE: the place among the
; racers left, after the FINISH's elimination); ARCADE: TIME 0 = lost, ENDURANCE: eliminated (the
; car stops, 2 s later the race is left as by the pause menu's quit, RESULT $ff)
rules:	tst.w	RESULT
	bne	.end
	tst.w	EOUT
	bne.s	.out
	move.w	LAP,d0
	cmp.w	$2058.w,d0
	blt.s	.t
	cmp.w	#2,$2152.w
	bne.s	.fin
	bsr	elim
	tst.w	EOUT
	bne.s	.out
	move.w	EPOS,RESULT
	move.w	#9,JING			; the finish (GB 01:52e1)
	rts
.fin:	move.w	TIMEV,TTTIME		; TIME TRIAL (gbmenu ttend)
	bsr	top3
	move.w	POSN,RESULT
	move.w	#9,JING
	rts
.t:	cmp.w	#1,$2152.w
	bne.s	.e
	tst.l	CLOCK
	beq.s	.e
	tst.w	TLEFT
	bne.s	.e
.out:	clr.l	SPEED
	tst.w	TOUT
	bne.s	.o1
	move.w	#5,JING			; its jingle (GB: TIME OVER 01:427f, eliminated 01:4231)
.o1:	addq.w	#1,TOUT
	cmp.w	#WIPEN,TOUT		; the GB's wipe drawn (hud.s)
	bcs.s	.e
	bsr	top3
	move.w	#$ff,RESULT
	move.w	#0,$20ae.w		; = the pause menu's quit ($a260)
	move.w	#$ffff,$20ac.w
	move.w	#1,$c1b18
	move.w	#$ffff,$c1b1a
.e:	rts
; after the line (GB 01:52c4 on): the car slows down straight ahead to a stop (FDV per frame, its
; lateral kept; $c1b2c: the TIME TRIAL ISR's speed, 50_road.py), the camera follows; FDEC frames
; later the GB's wipe (TOUT, hud.s), WIPEN frames later Burnout's finish wait ($86e2, its $b4 frames
; made endless by 50_road.py) ends: the race is left
.end:	cmp.w	#$ff,RESULT
	beq.s	.e
	move.l	PREVX,XLAT
	move.l	LASTSP,d0
	sub.l	#FDV,d0
	bpl.s	.sp
	moveq	#0,d0
.sp:	move.l	d0,SPEED
	move.l	d0,$c1b2c
	cmp.w	#FDEC,FEND
	bcc.s	.wp
	addq.w	#1,FEND
	rts
.wp:	addq.w	#1,TOUT
	cmp.w	#WIPEN,TOUT
	bcs.s	.e
	move.w	#1,$c1b18
	rts

; RPOS = the player's place, TOP3 = GB ids ((1 - car) & 7) of the 8 racers by progress (lap
; x lap length + distance, in entries); racer 0 drives car $214e, racer $214e car 0, racer k car k
; (10_cars carpal)
top3:	move.w	POSN,RPOS
	move.l	$20c4.w,d1
	lsr.l	#5,d1
	lea	TOP3,a2
	moveq	#0,d6			; racers taken
	moveq	#7,d5
.pl:	move.l	#$80000000,d3
	moveq	#0,d4
	lea	R0,a0
	moveq	#0,d2
.r:	btst	d2,d6
	bne.s	.nx
	move.w	$66(a0),d0
	muls	d1,d0
	move.l	$24(a0),d7
	asr.l	#5,d7
	add.l	d7,d0
	cmp.l	d3,d0
	ble.s	.nx
	move.l	d0,d3
	move.w	d2,d4
.nx:	lea	$a4(a0),a0
	addq.w	#1,d2
	cmp.w	#8,d2
	bne.s	.r
	bset	d4,d6
	move.w	d4,d0
	bne.s	.o
	move.w	$214e.w,d0
	bra.s	.id
.o:	cmp.w	$214e.w,d0
	bne.s	.id
	moveq	#0,d0
.id:	neg.w	d0
	addq.w	#1,d0
	and.w	#7,d0
	move.b	d0,(a2)+
	dbra	d5,.pl
	rts

; a0 = table entry -> a2 = its objects file entry. The missile entry starts before every object;
; each object it moves forward past sits 6 bytes lower: those up to its place MOFF (not by the
; entry value: the missile entry takes the same values, a W picked next to it blanked the missile)
find:	move.w	4(a0),d0
	cmp.w	MOFF,d0
	bhi.s	.ok
	subq.w	#6,d0
.ok:	lea	OBJS,a2
	adda.w	d0,a2
	rts

; a0 = the table, a2 = its end mark: the FINISH banner (kind 6, the last entry, at n - 1 = right ahead of the grid) is
; blank before the line (the GB shows none at the start), its type after it
finish:	movem.l	d0/a0/a2,-(sp)
	cmpa.l	a0,a2
	beq.s	.e
	lea	-8(a2),a0
	cmpi.b	#6,2(a0)
	bne.s	.e
	bsr.s	find
	move.b	6(a0),d0
	tst.w	LAP
	bpl.s	.wr
	move.b	#BLANK,d0
.wr:	move.b	d0,2(a2)
.e:	movem.l	(sp)+,d0/a0/a2
	rts

; a0 = the table: every object's type back
restore: move.l	a0,-(sp)
.r:	cmpi.w	#$ffff,(a0)
	beq.s	.e
	bsr.s	find
	move.b	6(a0),2(a2)
	addq.l	#8,a0
	bra.s	.r
.e:	movea.l	(sp)+,a0
	rts

; GB racer id = (1 - car) & 7 (Ant Hill Mob = 5) -> d4
gbid:	moveq	#1,d4
	sub.w	$214e.w,d4
	andi.w	#7,d4
	rts

; a0 = entry (word entry, kind, GB x, word offset in the objects file, type, half-width)
hit:	cmpi.b	#5,2(a0)		; CHECK POINT (GB 01:5275, on passing): TIME +65, at most 99
	bne.s	.c
	move.w	#4,JING			; its jingle (GB 01:52b5; music.s)
	cmp.w	#2,$2152.w		; ENDURANCE: an elimination
	bne.s	.tm
	bsr	elim
.tm:	add.w	#65,TLEFT
	cmp.w	#99,TLEFT
	bls	.no
	move.w	#99,TLEFT
	rts
.c:	tst.w	CRASH
	bne	.no
	tst.w	JT			; in the air: no contact (GB: every handler but 5 / 6)
	bne	.no
	move.l	XLAT,d2
	neg.l	d2			; ours: Right = -, GB: Right = +
	asr.l	#8,d2
	muls	#88,d2
	divs	#EDGE8,d2		; g
	move.b	3(a0),d3		; GB x
	ext.w	d3
	add.w	d3,d2
	bpl.s	.abs
	neg.w	d2
.abs:	moveq	#0,d3
	move.b	7(a0),d3		; half-width
	cmp.w	d3,d2
	bge.s	.no
	bsr	gbid
	move.b	2(a0),d0
	cmpi.b	#1,d0
	beq	bonus
	cmpi.b	#9,d0			; the ramp works under a shield too (GB 01:538e)
	beq	ramp
	cmpi.b	#2,d0
	bne.s	.sh
	bsr	find			; the pyramid / rock vanishes on contact, shield or not (GB 01:51dd)
	move.b	#BLANK,2(a2)
	cmpi.w	#5,d4
	beq	bonus
	tst.w	SHIELD
	bne.s	.no
	bra.s	boom
.sh:	tst.w	SHIELD
	bne.s	.no
	cmpi.b	#3,d0
	beq.s	boom
	move.w	#$107,SFXQ		; GB effect 7 (01:5271 / 5342 / 538a)
	move.w	#$f0,HURT		; the portrait (GB C52F $78: 01:526c / 533d / 5385)
	clr.l	SPEED			; bushes, bridge posts
.no:	rts

; boom: the GB explosion (0:0e75: the car stopped at once) = Burnout's crash $d4b6, its GB crash
; sequence and timer (10_cars.py xcrash: explosion, wreck, hidden)
boom:	move.w	#$10c,SFXQ		; GB effect $0c (0:0ea6)
	move.w	#$f0,HURT		; the portrait (GB C52F $78 after it: 0:0e71, 01:4488, 51fe)
	movem.l	d0-d7/a0-a6,-(sp)	; (surf keeps registers across it)
	lea	R0,a0
	jsr	$d4b6
	clr.l	SPEED
	movem.l	(sp)+,d0-d7/a0-a6
	rts

; zap: opponent a3 hit by a projectile or the lightning (GB C518 1..$7e, 01:5b56): Burnout's crash
; $d4b6, stopped at once (GB C50A = 0), its car's GB hit sequence: cloud, wreck (10_cars.py hcrash)
zap:	movem.l	d0-d7/a0-a6,-(sp)
	movea.l	a3,a0
	jsr	$d4b6
	movea.l	a3,a0
	jsr	HCRASH
	clr.l	$c(a3)
	move.w	#126,HITT		; the convoy stopped (GB C518 1..$7e, C50A = 0: pack)
	clr.w	PV
	movem.l	(sp)+,d0-d7/a0-a6
	rts

; ramp (GB 01:538e): from speed $40 a jump, the small hop below $140 (profiles 01:6534 / 6546, the
; racer id 2's long glide 01:6598); steering frozen as at take-off (surf)
ramp:	move.l	SPEED,d0
	cmp.l	#JMIN,d0
	blt.s	.e
	lea	JUMPS,a1
	cmp.l	#BIG,d0
	blt.s	.go
	lea	JUMPS+J1,a1
	cmpi.w	#2,d4
	bne.s	.go
	lea	JUMPS+J2,a1
.go:	move.l	a1,JP
	move.w	#1,JT
	move.w	#$10a,SFXQ		; GB effect $0a (01:53e4)
	move.l	XLAT,d0
	sub.l	PREVX,d0
	move.l	d0,JVX
.e:	rts

bonus:	bsr	find
	move.b	#BLANK,2(a2)
	tst.w	ROUL			; GB: no roulette while one runs or an item is held
	bne.s	.e
	tst.w	$2152.w			; TIME TRIAL (GB 01:51a4): the last small turbo at once, counted
	bne.s	.r
	move.w	#$80,ROUL
	move.w	#$10f,SFXQ		; GB effect $0f (01:51ae)
	move.w	#4,HELD
	addq.w	#1,TTPICK
	rts
.r:	move.w	#1,ROUL
	move.w	#$10e,SFXQ		; GB effect $0e (01:51c1), until the next one
	move.l	CLOCK,d0		; random start (GB: C1E6 + FF9E)
	add.l	XLAT,d0
	andi.w	#15,d0
	move.w	d0,RIDX
.e:	rts

; every race frame after the line: roulette, fire, turbo, shield, freeze, projectile
items:	bsr	gbid
	move.w	#FIRECOL,$f14000	; fire: a new press (read every frame, ready or not)
	move.l	$f14000,d6
	not.l	d6
	andi.w	#2,d6
	move.w	PAD,d1
	move.w	d6,PAD
	not.w	d1
	and.w	d1,d6
	move.w	ROUL,d0
	beq.s	.tm
	btst	#7,d0
	bne.s	.rdy
	andi.w	#15,d0
	bne.s	.st
	addq.w	#1,RIDX
	andi.w	#15,RIDX
.st:	addq.w	#1,ROUL
	btst	#7,ROUL+1
	beq.s	.ri
	move.w	#$10f,SFXQ		; ready: GB effect $0f (01:5416)
	bra.s	.tm
.ri:
	move.w	d4,d0
	lsl.w	#4,d0
	add.w	RIDX,d0
	lea	ITEMS,a1
	moveq	#0,d1
	move.b	(a1,d0.w),d1
	move.w	d1,HELD
	bra.s	.tm
.rdy:	tst.w	d6
	beq.s	.tm
	tst.w	CRASH
	bne.s	.tm
	bsr	use
.tm:	tst.w	BOOST			; turbo: timer, then the bonus fades by 4
	beq.s	.bf
	subq.w	#1,BOOST
	bra.s	.ba
.bf:	subq.w	#4,BV
	bpl.s	.ba
	clr.w	BV
.ba:	move.w	BV,d0
	mulu	#7,d0
	lsr.l	#6,d0			; 7/16, / 4 for the GB pace (20_tracks.py PACE)
	add.l	d0,DIST
	tst.w	SHIELD
	beq.s	.fz
	subq.w	#1,SHIELD
.fz:	tst.w	FREEZE
	beq.s	.ms
	subq.w	#1,FREEZE
	move.w	FREEZE,d0		; thunder: GB effect $12 at these (01:4555, table 01:4699 from C1FB $78)
	lea	BOLTT,a1		; the bolt (GB 01:4555: table 01:469a by C1FB; hud.s draws it)
	move.b	(a1,d0.w),d1
	ext.w	d1
	move.w	d1,BOLTN
	lea	THUNDER(pc),a1
	moveq	#11,d1
.th:	cmp.b	(a1)+,d0
	dbeq	d1,.th
	bne.s	.nt
	move.w	#$112,SFXQ
.nt:
.ms:	tst.w	MT
	beq.s	.e
	bra	missile
.e:	rts

; the held item is used (GB 01:545d)
use:	move.w	HELD,d0
	cmpi.w	#4,d0
	bhi.s	.pj
	tst.w	BV			; 1-4 turbo (not while one runs)
	bne	urts
	move.w	#255,BV
	move.w	#64,BOOST
	cmpi.w	#1,d0
	bne.s	.t
	move.w	#255,BOOST
	move.w	#8,JING			; 1 (the red S arrow): its jingle, the tune saved (GB 01:54ab)
	bra	gone
.t:	move.w	#$10b,SFXQ		; 2-4: GB effect $0b (01:54a7 / 54e7)
	cmpi.w	#4,d0
	beq	gone
	bra	more
.pj:	cmpi.w	#10,d0
	bhi.s	.sh
	tst.w	MT			; 5-7, 8-10 projectile (not while one flies)
	bne	urts
	moveq	#0,d1
	cmpi.w	#8,d0
	bcs.s	.k
	moveq	#1,d1
.k:	move.w	d1,MK
	addi.w	#$110,d1		; GB effect $10 / $11 (01:5554 .. 55ab)
	move.w	d1,SFXQ
	move.w	#60,MT
	move.l	DIST,MPOS
	move.l	XLAT,MX
	cmpi.w	#7,d0
	beq	gone
	cmpi.w	#10,d0
	beq	gone
	bra	more
.sh:	cmpi.w	#11,d0
	bne.s	.gh
	move.w	#2*$d0,SHIELD		; GB C1F4 $d0, -1 every 2 frames
	move.w	d0,SHKIND
	move.w	#6,JING			; GB 01:5506
	move.w	#255,BV
	move.w	#255,BOOST
	bra	gone
.gh:	cmpi.w	#12,d0
	bne.s	.fr
	move.w	#2*$b0,SHIELD		; GB C1F3 $b0, -1 every 2 frames
	move.w	d0,SHKIND
	move.w	#7,JING			; GB 01:54eb
	bra	gone
.fr:	move.w	#120,FREEZE		; 13 (the rival shown is hit: pack)
gone:	clr.w	HELD
	clr.w	ROUL
urts:	rts
more:	addq.w	#1,HELD			; one use less (the next icon)
	rts
THUNDER: dc.b	116,108,96,84,76,64,52,44,32,24,16,4
	.even

; opponents' shots (GB, not in TIME TRIAL: 01:5be2 cooldown and aim, 01:5c74 fire, 0:0d4a flight,
; 0:0e20 contact, 01:4116 stun). The cooldown ECD (by difficulty, 01:5c58) goes down by RATE[the
; rival's GB id] per frame (/ 2 for the player's GB id 3); then the rival (the car shown: pack),
; 48-112 GB steps ahead and not crashed, aims 48 frames and leaves a shot on the road at its
; place (GB effect $0d): an oil slick (ESK 1: STUN 112 frames, effect 9 every 16, steering forced; not for
; GB id 4) or a bomb (ESK -1: explosion), met within 8 GB steps and 24 GB units of the car;
; nothing under a shield, in the air or in a crash. While aiming, the rival steers 1 GB unit per
; frame to the player's line (01:5c39); not while shoved (bump).
eshot:	tst.w	STUN
	beq.s	.fl
	subq.w	#1,STUN
	move.w	STUN,d0
	andi.w	#15,d0
	bne.s	.fl
	move.w	#$109,SFXQ		; GB effect 9 (01:4126)
.fl:	tst.w	ESK
	beq	.cd
	move.l	ESP,d0
	sub.l	DIST,d0			; the shot's distance ahead
	bmi.s	.gone			; passed (GB C523 >= $78)
	cmp.l	#GSTEP*120,d0		; a new lap
	bge.s	.gone
	cmp.l	#GSTEP*8,d0		; contact window (GB C523 >= $70)
	bge.s	.cd
	tst.w	CRASH
	bne.s	.cd
	tst.w	JT
	bne.s	.cd
	tst.w	SHIELD
	bne.s	.cd
	move.l	XLAT,d0
	sub.l	EX,d0
	bpl.s	.ab
	neg.l	d0
.ab:	cmp.l	#EDGE8*256*24/88,d0
	bge.s	.cd
	tst.w	ESK
	bmi.s	.bm
	bsr	gbid
	cmpi.w	#4,d4
	beq.s	.cd
	move.w	#$70,STUN		; (again each frame in the window, as the GB's)
	move.w	#$f0,HURT		; (GB C52F $78: 0:0e5a)
	bra.s	.cd
.bm:	clr.w	ESK
	bsr	boom
	bra.s	.cd
.gone:	clr.w	ESK
.cd:	tst.w	$2152.w			; TIME TRIAL: alone
	beq	.e
	tst.w	FREEZE			; opponents stopped: their logic skipped (GB 01:5b6a)
	bne	.e
	tst.w	RESULT
	bne	.e
	move.w	RIV,d5			; the rival (pack) -> a3, d3 = its gap, d5 = its racer
	beq	.e
	move.w	d5,d0
	mulu	#$a4,d0
	lea	R0,a3
	adda.l	d0,a3
	move.l	$24(a3),d3
	sub.l	DIST,d3
	tst.w	ECD
	beq.s	.rdy
	bsr	rgid
	lea	RATE(pc),a1
	moveq	#0,d1
	move.b	(a1,d5.w),d1
	bsr	gbid
	cmpi.w	#3,d4
	bne.s	.h
	lsr.w	#1,d1
.h:	sub.w	d1,ECD
	bcc	.e
	clr.w	ECD
	rts
.rdy:	tst.w	ESK			; one shot at a time; the rival crashed or out of the window: aim again
	bne	.na
	tst.w	$6e(a3)
	bne.s	.na
	tst.w	RB
	bne.s	.na
	cmp.l	#GSTEP*48,d3
	ble.s	.na
	cmp.l	#GSTEP*112,d3
	bgt.s	.na
	move.l	#GU,d0
	bsr	steer
	addq.w	#1,EAIM
	cmp.w	#48,EAIM
	bcs.s	.e
	clr.w	EAIM
	bsr.s	ecd
	move.l	CLOCK,d0		; kind at random (GB: C1E6 + FF9E)
	add.l	XLAT,d0
	moveq	#1,d1
	btst	#0,d0
	bne.s	.k
	moveq	#-1,d1
.k:	move.w	d1,ESK
	move.l	$24(a3),ESP
	move.l	RX,EX			; at its x
	move.w	#$10d,SFXQ		; GB effect $0d (01:5c8d)
	rts
.na:	clr.w	EAIM
.e:	rts
ecd:	bsr.s	ecdv
	move.w	d0,ECD
	rts
ecdv:	move.w	$204a.w,d0		; cooldown by difficulty (GB 01:5c58 / 5d02: BABY $ffff, PRO $4000, KAMIKAZE $1000)
	add.w	d0,d0
	lea	ECDS(pc),a1
	move.w	(a1,d0.w),d0
	rts
ECDS:	dc.w	$ffff,$4000,$1000
RATE:	dc.b	$80,$18,$30,$10,$40,$38,$28,$20	; cooldown per frame by the rival's GB id (01:6279)

; d5 = a racer -> its GB id: (1 - car) & 7 (racer $214e drives car 0, racer k car k)
rgid:	cmp.w	$214e.w,d5
	bne.s	.car
	moveq	#0,d5
.car:	neg.w	d5
	addq.w	#1,d5
	andi.w	#7,d5
	rts

; RX d0 towards the player's line (GB 01:5c39 / 5ce2: up when left of it, else down)
steer:	move.l	RX,d1
	cmp.l	XLAT,d1
	blt.s	.up
	neg.l	d0
.up:	add.l	d0,d1
	move.l	d1,RX
	rts

; contacts with the rival (GB, not in TIME TRIAL; Burnout's are off: 50_road.py). The rival (pack)
; 0-5 GB steps ahead, within 32 GB units of the player's line, the player on the ground, not
; bouncing, not a ghost (01:5d29): the lighter car (WGT by GB id, 01:5da8; under the W shield the
; rival) is pushed away from the other, effect 7. The rival: 23 frames aside and hopping (0:0bbe,
; tables 0:0cea), within 72 GB units, then free again; the player (01:5d7e, as the bushes'
; 01:5254): stopped, 14 steps of 4 frames aside and hopping (01:6299, 01:62f6), no contact
; meanwhile. When 11 GB steps ahead or less, not shoved, the race on, the rival steers 2 GB units
; per frame to the player's line (01:5cd3). Called after surf (JUMPH, PREVX are this frame's).
bump:	tst.w	$6e4c0
	beq	.e
	clr.w	RH
	move.w	PB,d2
	beq.s	.rv
	move.w	PBI,d1
	addq.w	#1,PBI
	move.w	d1,d0
	lsr.w	#2,d0			; the step
	cmpi.w	#14,d0
	bcs.s	.pb
	clr.w	PB
	bra.s	.rv
.pb:	add.w	d0,d0
	lea	BNC(pc),a1
	moveq	#0,d3
	move.b	1(a1,d0.w),d3		; up (GB px)
	add.w	d3,d3
	add.w	d3,JUMPH
	andi.w	#3,d1			; a step's first frame: aside (GB C1E4)
	bne.s	.rv
	moveq	#0,d3
	move.b	(a1,d0.w),d3
	muls	#GU,d3
	muls	d2,d3
	add.l	d3,XLAT
	add.l	d3,PREVX
.rv:	moveq	#0,d0			; the car tilted at the bounce's steps 1-6 (GB 01:62fa-630e: sprite
	move.w	PB,d1			; entry byte 0 / 1 instead of $d0 / $d2)
	beq.s	.tp
	move.w	PBI,d2			; (+ 1 above: this frame's is PBI - 1)
	subq.w	#1,d2
	lsr.w	#2,d2
	subq.w	#1,d2
	cmpi.w	#6,d2
	bcc.s	.tp
	move.w	d1,d0
.tp:	jsr	PBPOSE			; (10_cars: src/carpal.s pbpose)
	move.w	RIV,d5
	bne.s	.on
	clr.w	RB			; GB 01:5b40
	rts
.on:	tst.w	HITT			; the rival hit: no contact (GB 01:5b56)
	bne	.e
	move.w	RB,d0
	beq.s	.st
	addq.w	#1,RB			; shoved
	move.w	d0,d1
	andi.w	#$7f,d0
	moveq	#0,d2
	lea	SHV(pc),a1
	move.b	(a1,d0.w),d2
	mulu	#GU,d2
	tst.b	d1
	bmi.s	.sr
	neg.l	d2
.sr:	add.l	RX,d2
	cmp.l	#GU*72,d2
	ble.s	.lo
	move.l	#GU*72,d2
.lo:	cmp.l	#-GU*72,d2
	bge.s	.hi
	move.l	#-GU*72,d2
.hi:	move.l	d2,RX
	moveq	#0,d2
	move.b	SHY-SHV(a1,d0.w),d2
	add.w	d2,d2
	move.w	d2,RH
	addq.w	#1,d0
	cmpi.w	#$18,d0
	bcs	.e
	clr.w	RB
	rts
.st:	tst.w	FREEZE			; (GB 01:5b6e: the rival's logic skipped)
	bne.s	.ct
	bsr	rgid			; d5 = its GB id
	tst.w	RCD			; resting (GB 01:5c90): RCD -= RATE[its id], no pursuit
	beq.s	.pu
	lea	RATE(pc),a1
	moveq	#0,d1
	move.b	(a1,d5.w),d1
	sub.w	d1,RCD
	bcc.s	.r0
	clr.w	RCD
.r0:	clr.w	RCN
	bra.s	.ct
.pu:	tst.w	d5			; (GB 01:5cc6: only the GB id 0 pursues the GB id 3)
	beq.s	.p3
	bsr	gbid
	cmpi.w	#3,d4
	beq.s	.r0
.p3:	tst.w	RESULT
	bne.s	.ct
	cmpi.w	#11,RGAP
	bgt.s	.ct
	move.l	#GU*2,d0
	bsr	steer
	addq.w	#1,RCN			; 40 frames, then a rest (GB 01:5cfb)
	cmpi.w	#$28,RCN
	bcs.s	.ct
	clr.w	RCN
	bsr	ecdv
	move.w	d0,RCD
.ct:	move.w	RIV,d5
	tst.w	PB			; contact?
	bne	.e
	tst.w	JT
	bne	.e
	tst.w	CRASH
	bne	.e
	cmpi.w	#5,RGAP
	bgt	.e
	tst.w	SHIELD
	beq.s	.ns
	cmpi.w	#12,SHKIND
	beq	.e
.ns:	move.l	XLAT,d0
	sub.l	RX,d0
	cmp.l	#GU*32,d0
	bge	.e
	cmp.l	#-GU*32,d0
	blt	.e
	moveq	#1,d6			; +$28 >= the rival's: the player pushed to + (left on screen: +$28 right =
					; negative; as GB C526 $81, PyBoy: C1E6 down = left), the rival to -
	tst.l	d0
	bpl.s	.dr
	moveq	#-1,d6
.dr:	move.w	#$107,SFXQ		; GB effect 7 (01:5d9a / 5da4)
	bsr	rgid
	bsr	gbid
	lea	WGT(pc),a1
	move.b	(a1,d4.w),d0
	cmp.b	(a1,d5.w),d0
	bcc.s	.sv			; the player as heavy: the rival
	tst.w	SHIELD
	bne.s	.sv			; (only W's left here)
	move.w	d6,PB
	move.w	#$f0,HURT		; the portrait (GB C52F $78: 01:5d95)
	clr.w	PBI
	clr.l	SPEED
	clr.w	STUN			; (GB C525)
	rts
.sv:	moveq	#1,d0
	tst.w	d6
	bpl.s	.sl
	move.w	#$81,d0
.sl:	move.w	d0,RB
.e:	rts
WGT:	dc.b	$60,$70,$40,$10,$80,$30,$20,$50	; by GB id (01:5da8)
SHV:	dc.b	0,2,2,4,4,4,4,2,4,1,4,3,3,4,4,3,3,4,3,2,1,1,1,1	; the rival shoved: aside (0:0cea)
SHY:	dc.b	0,3,3,5,5,5,6,6,6,6,7,7,7,7,7,6,6,6,6,5,5,5,3,3	; and up (- 0:0ceb)
BNC:	dc.b	0,4,4,7,4,8,4,7,3,4,2,4,1,0,4,1,4,1,3,0,3,0,2,0,1,0,0,0	; the player's bounce: aside,
	.even				; up by step (01:62f6: the 1st aside unused)

; projectile: moves ahead, homes on the rival (pack), hits it
missile: subq.w	#1,MT
	move.l	DIST,d0			; 2 entries per frame ahead of the player: the horizon (~104 entries,
	moveq	#60,d1			; 20_tracks.py PERSP) in 60 frames, as the GB's
	sub.w	MT,d1
	mulu	#2*32,d1
	add.l	d1,d0
	move.l	d0,MPOS
	move.w	RIV,d1			; the rival (pack; GB C517), if ahead -> a3, d3 = its gap
	beq.s	.done
	mulu	#$a4,d1
	lea	R0,a3
	adda.l	d1,a3
	move.l	$24(a3),d3
	sub.l	d0,d3
	bmi.s	.done
	move.l	$28(a3),d1		; home: 3 GB units (EDGE * 3 / 88) per frame
	sub.l	MX,d1
	move.l	#EDGE8*256*3/88,d2
	cmp.l	d2,d1
	bgt.s	.r
	neg.l	d2
	cmp.l	d2,d1
	bge.s	.h
.r:	move.l	d2,d1
.h:	add.l	d1,MX
	cmp.l	#3*32,d3		; hit: within 3 entries (> its 2 per frame) and 24 GB units
	bge.s	.done
	move.l	$28(a3),d1
	sub.l	MX,d1
	bpl.s	.pp
	neg.l	d1
.pp:	cmp.l	#EDGE8*256*24/88,d1
	bge.s	.done
	tst.w	$6e(a3)
	bne.s	.done
	bsr	zap
	clr.w	MT
	move.w	MK,d1			; GB effect $0c / $13 by kind (01:5bd8 / 5bde)
	beq.s	.c
	moveq	#$13-$0c,d1
.c:	addi.w	#$10c,d1
	move.w	d1,SFXQ
.done:	move.w	#1,MDRAW
	rts

; the missile entry: type, x, moved to MPOS in sorted order. Runs at the start of the next VBlank
; ISR, before it restarts the GPU ($8b1e, 50_road.py): the GPU walks the objects file while road runs
; (its flag $c1b3c, waited for at $8ba8, is set BEFORE its walk), and entries swapped under it showed
; the missile twice or not at all (doubled, blinking).
mdraw:	jsr	GSTOP			; (late.s) the GPU stopped, then the instruction the jsr replaced
	tst.w	RESULT			; TTF: 0 until the start, then +1 per VBlank until the result
	bne.s	.ck
	tst.w	$c1b1e			; start not given (or the race over: kept)
	beq.s	.inc
	tst.w	LAP
	bpl.s	.ck
	clr.l	TTF
	bra.s	.ck
.inc:	tst.w	$c1ab0			; paused (Burnout's flag: its own frame counters stop, $8b68)
	bne.s	.ck
	addq.l	#1,TTF
.ck:	tst.w	MDRAW
	beq.s	.idle
	clr.w	MDRAW
	movem.l	d0-d7/a0-a4,-(sp)
	bsr.s	.draw
	movem.l	(sp)+,d0-d7/a0-a4
.idle:	rts
.draw:	lea	OBJS,a2
	move.w	MOFF,d6
	moveq	#0,d7			; before the line: at the file's start
	tst.w	LAP
	bmi.s	.cap
	move.l	DIST,d7			; idle: parked (blank) where a shot starts
	tst.w	MT
	beq.s	.es
	move.l	MPOS,d7
	bra.s	.tg
.es:	tst.w	ESK			; an opponent's shot (while no missile flies): at ESP (+ CAR, as the racers)
	beq.s	.tg
	move.l	ESP,d7
	sub.l	#MLEAD,d7
.tg:	add.l	#CAR+MLEAD,d7		; drawn CAR units ahead as the racers (GPU $f03534): leaves from the car,
					; MLEAD past it: at the car's own depth and x the GPU's sprite sort went
					; wrong (the frame changed run to run: shown doubled / blinking)
	asr.l	#5,d7
	bpl.s	.lo
	moveq	#0,d7
.lo:	cmp.l	#$fffd,d7
	bls.s	.cap
	move.w	#$fffd,d7
.cap:	moveq	#23,d5			; at most 24 swaps a frame (before the GPU restart: a long move delays
.fw:	lea	6(a2,d6.w),a3		; it, the horizon goes down; from the file's start: a few after the line)
	cmp.w	(a3),d7			; next entry before the target: swap forward
	bls.s	.bk
	bsr	swap
	addq.w	#6,d6
	dbra	d5,.fw
	bra.s	.far
.bk:	tst.w	d6			; previous entry past the target: swap back
	beq.s	.dn
	lea	-6(a2,d6.w),a3
	cmp.w	(a3),d7
	bcc.s	.dn
	bsr	swap
	subq.w	#6,d6
	dbra	d5,.bk
.far:	moveq	#0,d7			; not there yet: blank, sorted (its predecessor's place)
	tst.w	d6
	beq.s	.pos
	move.w	-6(a2,d6.w),d7
.pos:	move.w	d7,(a2,d6.w)
	move.w	d6,MOFF
	move.b	#BLANK,2(a2,d6.w)
	rts
.dn:	move.w	d7,(a2,d6.w)
	move.w	d6,MOFF
	move.w	#BLANK,d0
	move.l	MX,d1
	move.w	MK,d2			; MISST / MXOFF kind: 0 / 1 missile, 2 / 3 shot (slick / bomb)
	tst.w	MT
	bne.s	.mi
	tst.w	ESK
	beq.s	.ty
	move.l	EX,d1
	moveq	#2,d2
	tst.w	ESK
	bpl.s	.mi
	moveq	#3,d2
.mi:	bsr	sidx
	lsl.w	#2,d0
	add.w	d2,d0
	lea	MISST,a1
	move.b	(a1,d0.w),d0
.ty:	move.b	d0,2(a2,d6.w)
	add.w	d2,d2
	lea	MXOFF,a1
	move.l	d1,d0			; objects x = -racer x / 128, minus half the bitmap (MXOFF: x = left edge)
	neg.l	d0
	asr.l	#7,d0
	sub.w	(a1,d2.w),d0
	andi.w	#$fffe,d0		; x even: bit 0 = REFLECT (20_tracks.py)
	move.w	d0,4(a2,d6.w)
	rts

; swap the missile entry (a2 + d6) and the entry at a3
swap:	lea	(a2,d6.w),a4
	move.l	(a4),d0
	move.w	4(a4),d1
	move.l	(a3),(a4)
	move.w	4(a3),4(a4)
	move.l	d0,(a3)
	move.w	d1,4(a3)
	rts

; GB special surfaces (01:63b1, the type under the car; nothing in the air): 1 river (speed capped at
; $80, half the acceleration, lateral grip 4/6), 2 bridge (speed capped at $140, the car shakes; not
; for the GB racer id 1), 3 ice (half the acceleration, grip 1/6, steering 15/17), 4 lava (explodes
; once per flow, GB C533). 1, 2 and 4 nothing under a shield. Grip: the lateral move per frame
; follows Burnout's own (steering, bends) by that fraction per frame (GB friction 6 / 4 / 1).
; Jump: the profile's byte = the sprite's y (GB px, x 2: the car is drawn x 2), steering frozen
; (GB: the pad held at take-off; racer id 2 steers), accelerating.
surf:	addq.w	#1,SFRM
	clr.w	JUMPH
	clr.w	ESURF
	bsr	gbid
	moveq	#6,d5			; grip 6/6
	tst.w	CRASH
	beq.s	.nocr
	clr.w	JT			; a crash ends a jump
	bra	.lat
.nocr:	tst.w	JT
	beq.s	.gnd
	movea.l	JP,a1
	move.b	(a1)+,d0
	cmpi.b	#$80,d0
	bne.s	.air
	clr.w	JT			; landed
	bra.s	.gnd
.air:	move.l	a1,JP
	ext.w	d0
	neg.w	d0
	add.w	d0,d0
	move.w	d0,JUMPH
	move.l	LASTSP,d0		; accelerating
	cmp.l	SPEED,d0
	ble.s	.acc
	move.l	d0,SPEED
.acc:	cmpi.w	#2,d4
	beq	.lat
	move.l	PREVX,d0
	add.l	JVX,d0
	move.l	d0,XLAT
	move.l	JVX,VXS
	bra	.end
.gnd:	bsr	sidx
	lsl.w	#2,d0
	lea	SURFS,a1
	movea.l	(a1,d0.w),a1
	move.w	(a1)+,d3		; the course's surface type
	move.l	DIST,d1
	lsr.l	#5,d1			; the player's entry
.span:	move.w	(a1)+,d0
	cmpi.w	#$ffff,d0
	beq	.off
	move.w	(a1)+,d2
	cmp.w	d0,d1
	bcs	.off			; spans are sorted
	cmp.w	d2,d1
	bcc.s	.span
	cmpi.w	#4,d3
	beq.s	.lava
	cmpi.w	#3,d3
	beq.s	.ice
	tst.w	SHIELD
	bne	.lat
	cmpi.w	#2,d3
	beq.s	.brid
	bsr	half			; 1 river
	move.w	#1,ESURF
	move.l	#RCAP,d6
	moveq	#RDEC,d7
	bsr	capsp
	moveq	#4,d5
	bra.s	.lat
.brid:	cmpi.w	#1,d4
	beq.s	.lat
	move.w	#3,ESURF
	move.l	#BIG,d6
	moveq	#BDEC,d7
	bsr	capsp
	btst	#3,SFRM+1		; GB: the sprite 1 px up every other 8 frames
	beq.s	.lat
	move.w	#1,JUMPH
	bra.s	.lat
.ice:	bsr	half
	move.w	#2,ESURF
	moveq	#1,d5
	bra.s	.lat
.lava:	tst.w	SHIELD
	bne.s	.lat
	tst.w	LAVAF
	bne.s	.lat
	move.w	#1,LAVAF
	bsr	boom
	bra.s	.lat
.off:	clr.w	LAVAF
.lat:	move.l	XLAT,d0
	sub.l	PREVX,d0		; Burnout's lateral move this frame
	tst.w	STUN			; stunned (GB 01:412a): steering forced, Left / Right by 32 frames
	beq.s	.nst
	move.l	#STV,d0
	btst	#5,STUN+1
	bne.s	.sl
	neg.l	d0
.sl:	move.l	PREVX,d1
	add.l	d0,d1
	move.l	d1,XLAT
.nst:
	cmpi.w	#6,d5
	bne.s	.slip
	move.l	d0,VXS
	bra.s	.end
.slip:	cmpi.w	#1,d5
	bne.s	.grip
	move.l	d0,d1			; ice: steering 15/17 (~7/8)
	asr.l	#3,d1
	sub.l	d1,d0
.grip:	move.l	VXS,d1
	sub.l	d1,d0
	muls	d5,d0
	divs	#6,d0
	ext.l	d0
	add.l	d0,d1
	move.l	d1,VXS
	add.l	PREVX,d1
	move.l	d1,XLAT
.end:	move.l	XLAT,PREVX
	move.l	SPEED,LASTSP
	rts

; engsp (every race frame from the line): the GB speed C1D3 the engine's pitch follows (music.s; GB
; 01:41fe-435f), not Burnout's (~6 x slower to its top, ~16 % above the GB's): ENGT = the player's GB
; id's 01:4731 words: max on the flat, brake and acceleration by surface (C1E0 0 / 2 / 4). The car
; stopped (Burnout's speed 0: start, bounce, crash) -> 0. Pad: C brakes, B accelerates, else -1.
; Shortcut: the hills' max (uphill / downhill words) not kept. Capped at max x SPEED / SREF: the pitch
; drops with the car (Burnout's walls, off-road, coasting), rises back at its pace.
engsp:	move.w	ESPD,d0
	tst.l	SPEED
	beq	.zero
	bsr	gbid
	mulu	#14,d4
	lea	ENGT,a1
	adda.w	d4,a1
	moveq	#-4,d1			; race over (GB 01:468b), bouncing (01:4691)
	tst.w	RESULT
	bne	.add
	tst.w	FEND
	bne	.add
	tst.w	PB
	bne.s	.add
	moveq	#-8,d1			; exploding (01:468d)
	tst.w	CRASH
	bne.s	.add
	move.w	ESURF,d2
	cmpi.w	#1,d2
	bne.s	.nr
	cmpi.w	#$80,d0			; river above $80 (01:4689)
	bcc.s	.add
.nr:	cmpi.w	#3,d2
	bne.s	.sf
	moveq	#-2,d1			; bridge above $140 (01:468f)
	cmpi.w	#$140,d0
	bcc.s	.add
	moveq	#0,d2			; (else the road's words)
.sf:	add.w	d2,d2
	tst.w	JT
	bne.s	.thr			; in the air: the pad held (GB 01:41db)
	move.w	#$81fb,$f14000		; C (pad column bit 1, active low): brake (GB 01:42f6)
	move.l	$f14000,d3
	btst	#1,d3
	bne.s	.nbk
	move.w	2(a1,d2.w),d1
	bra.s	.add
.nbk:	move.w	#$81fd,$f14000		; B: accelerate (GB 01:430a), else coast -1
	move.l	$f14000,d3
	moveq	#-1,d1
	btst	#1,d3
	bne.s	.add
.thr:	moveq	#-1,d1
	cmp.w	(a1),d0
	bhi.s	.add			; above the max: -1 (GB 01:4319)
	add.w	8(a1,d2.w),d0
	cmp.w	(a1),d0
	bls.s	.cap
	move.w	(a1),d0
	bra.s	.cap
.add:	add.w	d1,d0
	bpl.s	.cap
.zero:	moveq	#0,d0
	bra.s	.st
.cap:	move.w	SPEED+2,d2		; the car slowed (walls, off-road, coasting): at most the max x
	cmp.w	SREF,d2			; Burnout's speed / its top reached (SREF, ratchets up)
	bls.s	.cf
	move.w	d2,SREF
.cf:	tst.w	SREF
	beq.s	.st
	mulu	(a1),d2
	divu	SREF,d2
	cmp.w	d2,d0
	bls.s	.st
	move.w	d2,d0
.st:	move.w	d0,ESPD
	rts

; half the acceleration of this frame
half:	move.l	SPEED,d0
	sub.l	LASTSP,d0
	ble.s	.e
	asr.l	#1,d0
	add.l	LASTSP,d0
	move.l	d0,SPEED
.e:	rts

; speed above d6: down by d7 from the last frame's, not below d6 (GB 01:42c9 / 42e2)
capsp:	move.l	SPEED,d0
	cmp.l	d6,d0
	ble.s	.e
	move.l	LASTSP,d0
	sub.l	d7,d0
	cmp.l	d6,d0
	bge.s	.lo
	move.l	d6,d0
.lo:	cmp.l	SPEED,d0
	bge.s	.e
	move.l	d0,SPEED
.e:	rts

; the racers' sprite descriptors +0 (height above the road) = the word at racer +$34 (Burnout's
; crash hops; was GPU $f03570, nopped by 50_road.py), + the jump for the player (+ HIDEY: hidden)
HIDEY	equ	2000			; px: far above the screen (the GPU clips the sprite whole)
vdesc:	moveq	#0,d1			; the player's car hidden: a bolt on it (GB 01:4555), the ghost's odd
	tst.w	BOLTN			; frames (01:4544)
	bne.s	.hd
	tst.w	SHIELD
	beq.s	.go
	cmpi.w	#12,SHKIND
	bne.s	.go
	btst	#0,SFRM+1
	beq.s	.go
.hd:	move.w	#HIDEY,d1
.go:	lea	DLIST,a1
	lea	R0,a2
	moveq	#7,d2
.v:	movea.l	(a1)+,a3
	move.l	$34(a2),d0
	beq.s	.nx
	movea.l	d0,a4
	move.w	(a4),d0
	cmpa.l	#R0,a2
	bne.s	.op
	add.w	JUMPH,d0
	add.w	d1,d0
	movea.l	28(a1),a4		; racer k+8's descriptor: GPU $f0362e path (+$68 set, ARCADE)
	move.w	JUMPH,(a4)
	add.w	d1,(a4)
	bra.s	.put
.op:	move.w	RH,d3			; an opponent: shown if the rival (pack; its hop: bump), on both paths
	tst.w	$6e4c0
	beq.s	.sh
	moveq	#7,d4
	sub.w	d2,d4			; its racer
	cmp.w	RIV,d4
	beq.s	.sh
	move.w	#HIDEY,d3
.sh:	add.w	d3,d0
	movea.l	28(a1),a4
	move.w	d3,(a4)
.put:	move.w	d0,(a3)
.nx:	lea	$a4(a2),a2
	dbra	d2,.v
	rts

; shade: New York / Michigan (20_tracks.py DEPTHJ): the GB shades their road by screen line, so the row
; words of the JN entries from the camera (= the player's entry, Burnout's camera) in the track file
; (TRACK, 4 bytes per entry, lap wraps) = e % P + DEPTHS blob's base for that offset; and the
; ground (GROUNDRAM, a word per half entry) of the 2 JN half entries from the camera's = the band
; colour faded for that offset (night / fog: 20_tracks.py FADE). From road (each frame, GPU running:
; a line may read the previous frame's word). Blob: words P, entries, JN, NH (GROUNDRAM's length), then the
; words ready to copy: P rows (by e % P) of JN, 64 rows (by half entry & 63, roadcol's band period) of 2 JN.
; (Copies only: the GPU leaves the bus so little that each access counts. Working the words out here took up
; to 7.5 ms a frame: New York and Michigan never started at 60 Hz.) Test: tools/shadetest.py
shade:	movem.l	d0-d7/a0-a3,-(sp)
	bsr	sidx
	lsl.w	#2,d0
	lea	DEPTHS,a0
	move.l	(a0,d0.w),d0
	beq	.none
	movea.l	d0,a2
	moveq	#0,d3
	moveq	#0,d7
	move.w	(a2)+,d2		; P
	move.w	(a2)+,d3		; entries
	move.w	(a2)+,d5		; JN
	move.w	(a2)+,d7		; NH
	move.w	d5,d6
	add.w	d6,d6			; 2 JN: a row's bytes, and the half entries
	move.l	DIST,d4
	asr.l	#5,d4			; the camera's entry
	bpl.s	.lo
	add.l	d3,d4
.lo:	cmp.l	d3,d4
	bcs.s	.in
	sub.l	d3,d4
	bra.s	.lo
.in:	move.l	d4,d1
	divu	d2,d1
	swap	d1			; e % P
	mulu	d6,d1
	lea	(a2,d1.l),a0
	lea	TRACK,a1
	move.l	d4,d0
	lsl.l	#2,d0
	adda.l	d0,a1
	sub.l	d4,d3			; entries to the lap's end
	moveq	#0,d0
	move.w	d5,d0
	cmp.l	d3,d0
	bls.s	.fit
	move.w	d3,d0
.fit:	sub.w	d0,d5
	moveq	#0,d4
	move.w	d0,d4
	bsr	cp4
	tst.w	d5
	beq.s	.gnd
	move.l	d4,d0			; the lap wraps: row 0 for entry n (= entry 0): the row with 0 at offset d4
	divu	d2,d0
	swap	d0
	tst.w	d0
	beq.s	.r0
	neg.w	d0
	add.w	d2,d0
.r0:	mulu	d6,d0
	add.l	d4,d4
	add.l	d4,d0
	lea	(a2,d0.l),a3
	movea.l	a3,a0
	move.w	d5,d0
	bsr	cp4			; entry n + i = Burnout's look-ahead copy of entry i (the GPU reads it before
	movea.l	a3,a0			; the line), both written
	lea	TRACK,a1
	move.w	d5,d0
	bsr	cp4
.gnd:	mulu	d6,d2
	adda.l	d2,a2			; the ground's rows
	move.l	DIST,d4
	asr.l	#4,d4			; the camera's half entry
	moveq	#63,d0
	and.w	d4,d0
	mulu	d6,d0
	add.l	d0,d0
	lea	(a2,d0.l),a0
	sub.l	d4,d7			; half entries to the lap's end
	ble.s	.none
	moveq	#0,d0
	move.w	d6,d0
	cmp.l	d7,d0
	bls.s	.g1
	move.w	d7,d0
.g1:	lea	GROUNDRAM,a1
	move.l	d4,d1
	add.l	d1,d1
	bpl.s	.pos
	move.w	d0,d5			; < 0 on the grid: GROUNDRAM's end, the GPU's word (distance >> 4) & $ffff,
	add.l	d4,d0			; then half entry 0: the start
	bgt.s	.two
	moveq	#0,d0
.two:	sub.w	d0,d5
	move.w	d0,d4
	adda.l	d1,a1
	adda.l	#$20000,a1
	move.w	d5,d0
	bsr.s	cp2
	move.w	d4,d0
	moveq	#0,d1
	lea	GROUNDRAM,a1
.pos:	adda.l	d1,a1
	bsr.s	cp2
.none:	movem.l	(sp)+,d0-d7/a0-a3
	rts

cp2:	moveq	#15,d1			; d0 words (a0)+ -> (a1)+
	and.w	d0,d1
	lsr.w	#4,d0
	bra.s	.e
.lp:	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
.e:	dbra	d0,.lp
	bra.s	.f
.wd:	move.w	(a0)+,(a1)+
.f:	dbra	d1,.wd
	rts

cp4:	moveq	#7,d1			; d0 words (a0)+ -> (a1), 4 bytes apart
	and.w	d0,d1
	lsr.w	#3,d0
	bra.s	.e
.lp:	move.w	(a0)+,(a1)
	move.w	(a0)+,4(a1)
	move.w	(a0)+,8(a1)
	move.w	(a0)+,12(a1)
	move.w	(a0)+,16(a1)
	move.w	(a0)+,20(a1)
	move.w	(a0)+,24(a1)
	move.w	(a0)+,28(a1)
	lea	32(a1),a1
.e:	dbra	d0,.lp
	bra.s	.f
.wd:	move.w	(a0)+,(a1)
	addq.l	#4,a1
.f:	dbra	d1,.wd
	rts
