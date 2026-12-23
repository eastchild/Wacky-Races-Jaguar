; GB race HUD (patches/40_hud.py, tools/gbhud.py). Lives in the cart. Burnout's 1P GPU program ends
; each race OP list with its HUD bitmap (template at ($6d3fc), 16 bytes); patched to copy SRC (24
; bytes: one scaled 8 bpp bitmap at the menus' scale, GB 160x48, 0 = transparent, colours = CLUT
; 241-255, LINK = STOP) instead. hud runs every frame (jmp from the start of the 68000 HUD update
; $c268): SRC, the colours, and the bitmap: static part (BONUS, unit) when the racer/unit changes,
; the portrait's face, POS, TIME, speed and the LAP ring (race progress) when they change. Symbols from
; 40_hud.py: OBJ OBJ3 WOT WOF WXFULL WOBJ WIPET PALS SLIST FACES POSTAB NTAB STAB TENS UNITS SPD RINGTAB TSTART KMHK ITEMT ICOLS TTDIG TTCOL, WIPES NST, countdown: CDIMG
; CDSEQ NCD CDGO OBJ2 CDB CDOBJ, lightning: BIMG BLEN BOT BCOL, place at the line: PIMG PLEN
; POT POTW.
	.68000
	.include	"ram.inc"
	.org	0
	bra.w	hud			; +0: the HUD (jmp from $c268)
	bra.w	cdstart			; +4 (40_hud.py race_start)
	bra.w	wt			; +8: the race's exit, waiting for its fade (40_hud.py, at $8722)
	bra.w	bgx			; +12 (below)
	bra.w	olp			; +16: the race ISRs' OLP write (40_hud.py, $8b14 / $8d14 / $8f64)
; The race starts with an ISR showing a STOP list (BG only: white since gbmenu's go), then its main ISR
; shows the GPU's lists: their first 2 or so were BLACK in VJ (BG black from the GPU's line records, no
; objects, not even the start wipe in SRC). The STOP list (swapped OLP $ef500006) is kept for the
; main ISR's first OLPH frames (OLPN counts them; reset while the first ISR runs).
; Also the wipe (hud's `wipe`, late in the ISR: the OP had shown the top lines with the old object, a
; step behind): its object and 2 colours are staged (WSTG, WCOL at WCAD) and applied here, at the ISR's
; start, before the display.
OLPH	equ	4
OLPN	equ	SIG+20
WSTG	equ	WOBJ+128		; 24 bytes: the next WOBJ
WCOL	equ	WOBJ+152		; .l dark << 16 | light
WCAD	equ	WOBJ+156		; .l their CLUT address
WPEND	equ	WOBJ+160		; .w staged
WFUL	equ	WOBJ+162		; .w frames left to keep CLUT 254 / 255 the wipe's after its full cover
; The lightning's bolt (bolt) likewise: CDOBJ from BSTG at every ISR's start while BPEND is set.
BSTG	equ	CDOBJ+32		; 24 bytes: the bolt's CDOBJ
BPEND	equ	CDOBJ+56		; .w a bolt shown
olp:	tst.w	BPEND			; (registers saved by the ISR)
	beq.s	.nb
	lea	BSTG,a0
	lea	CDOBJ,a1
	moveq	#5,d1
.cb:	move.l	(a0)+,(a1)+
	dbra	d1,.cb
.nb:	tst.w	WPEND
	beq.s	.np
	clr.w	WPEND
	lea	WSTG,a0
	lea	WOBJ,a1
	moveq	#5,d1
.cp:	move.l	(a0)+,(a1)+
	dbra	d1,.cp
	movea.l	WCAD,a1
	move.w	WCOL,(a1)+		; CLUT words
	move.w	WCOL+2,(a1)
.np:	move.l	$c18ee,d0
	cmp.l	#$ef500006,d0
	bne.s	.gp
	clr.w	OLPN
	bra.s	.wr
.gp:	cmp.w	#OLPH,OLPN
	bcc.s	.wr
	addq.w	#1,OLPN
	move.l	#$ef500006,d0
.wr:	move.l	d0,$f00020
	rts
; +12: from the race module's exit (its 4 `move.w #0,$f00058`, 40_hud.py): BG black, or white after a
; lost race (the GB's wipe drawn): only BG shows (the boot ISR's STOP list) while the title module
; loads, until gbmenu's fall clears BG
bgx:	move.l	d0,-(sp)
	bsr	lost
	sne	d0
	ext.w	d0
	move.w	d0,$f00058
	move.l	(sp)+,d0
	rts
; the race's exit wait (`tst.w $b246 / bne.s`): the race ISR still shows its last OP list, no longer
; rebuilt (the OP consumes the wipe object in it: the race, its CLUT blacked, shows below). A lost race:
; every VBlank a fresh wipe alone (WOF, CLUT 254/255) in WOBJ+32 / +64 by turns (hud's wipe, still run,
; writes WOT in WOBJ), the ISR's OLP ($c18ee, written at its start: the other one is on screen) on it;
; then BG white (bgx) for once it is consumed
wt:	movem.l	d0/a0-a1,-(sp)
	lea	WOBJ+64,a1
.f:	move.l	$4.w,d0
.v:	cmp.l	$4.w,d0			; the race ISR's VBlank
	beq.s	.v
	bsr	lost
	beq.s	.n
	move.l	a1,d0
	eori.w	#$60,d0
	movea.l	d0,a1
	lea	WOF,a0
	move.l	(a0)+,(a1)
	move.l	(a0)+,4(a1)
	move.l	(a0)+,8(a1)
	move.l	(a0)+,12(a1)
	move.l	(a0)+,16(a1)
	move.l	(a0)+,20(a1)
	swap	d0
	move.l	d0,$c18ee
.n:	tst.w	$b246
	bne.s	.f
	bsr.s	bgx
	movem.l	(sp)+,d0/a0-a1
	rts
; GB start countdown (40_hud.py race_start: replaces Burnout's "ready, set, go" at $8668): CDF = 0,
; then the race waits until hud has shown CDGO frames of it (the GB's start)
cdstart: movem.l	d0-d7/a0-a3,-(sp)
	bsr	sig			; the HUD's static part here, under the wipe: 11 ms, too long for the ISR
	movem.l	(sp)+,d0-d7/a0-a3
.wp:	jsr	$8ae6			; one frame, until the GB's start wipe is over (hud: STW)
	cmp.w	#NST,STW
	bcs.s	.wp
	move.w	#-2,CDV
	lea	CDIMG,a0		; CDOBJ a valid object: linked a frame before olp fills it, else the OP
	lea	CDOBJ,a1		; ran away from its link, 0
	moveq	#5,d0
.c:	move.l	(a0)+,(a1)+
	dbra	d0,.c
	clr.w	CDF
.wt:	jsr	$8ae6			; one frame
	cmp.w	#CDGO,CDF
	bcs.s	.wt
	rts
SRC	equ	HB-32			; the object copied by the GPU (= 40_hud.py)
POSV	equ	SIG+4			; values shown (-1 = to draw; TIMEV SIG+6, TLEFT SIG+12: ram.inc)
SPDV	equ	SIG+8
RINGV	equ	SIG+10
LSEC	equ	SIG+14			; race clock seconds counted
LLAP	equ	SIG+16			; player's laps counted
ITEMV	equ	SIG+18			; item icon shown
FACEV	equ	SIG+22			; portrait shown: face | shaken << 8
CDV	equ	SIG+28			; what CDB holds: $100 the bolts, $200 the places
LAP	equ	RBASE+$66		; player (racer 0; RBASE: 90_racers.py) +$66: lap, -1 before the line, then 0..
DIST	equ	RBASE+$24		; +$24: distance in the lap (lap length $20c4)
SPEED	equ	RBASE+$0c		; +$0c

hud:	movem.l	d0-d7/a0-a5,-(sp)
	lea	OBJ,a0
	cmp.w	#NCD,CDF		; countdown: the HUD object links to CDOBJ, its image
	bcc.s	.bo
	clr.w	BPEND			; (a bolt left by the last race)
	bsr	count
	bmi.s	.o
	lea	OBJ2,a0
	bra.s	.o
.bo:	bsr	plc			; the line passed in places 1-3: the GB's "1ST" / "2ND" / "3RD"
	bcs.s	.pl			; in CDOBJ
	move.w	BOLTV,d0		; after it: a bolt (road.s) in CDOBJ (olp)
	bne.s	.bt
	clr.w	BPEND
	bra.s	.o
.pl:	bsr	place
	lea	OBJ2,a0
	bra.s	.o
.bt:	bsr	bolt
	lea	OBJ2,a0
.o:	bsr.s	cover
	bne.s	.nc			; (wipe sets SRC: never the HUD alone, the GPU copies it any time)
	lea	SRC,a1
	moveq	#5,d0
.cp:	move.l	(a0)+,(a1)+
	dbra	d0,.cp
.nc:	bsr.s	cover
	beq.s	.up
	bsr	wipe			; Z: full cover (the HUD hidden: not updated, its CLUT
	bne.s	.ws			; 254 / 255 the wipe's), and 8 frames after it: the list on
	move.w	#8,WFUL			; screen lags (TIME TRIAL: 2+ frames) and still shows the full
	bra.s	.nw			; cover (update's icon colours turned its lines grey; the slide
.ws:	tst.w	WFUL			; reveals the icon ~30 frames later)
	beq.s	.up
	subq.w	#1,WFUL
	bra.s	.nw
.up:	bsr	update
.nw:	movem.l	(sp)+,d0-d7/a0-a5
	movea.l	$c1ae0,a6		; the instruction replaced at $c268
	jmp	$c26e

; Z clear = the GB's wipe (race lost, or FDEC frames after the line): road.s TOUT running (kept once
; RESULT is set, also through the racers' reset as the race is left), or RESULT $ff (gbmenu clears
; RESULT before a race)
lost:	tst.w	TOUT
	bne.s	.e
	cmp.w	#$ff,RESULT.w
	seq	d0
	tst.b	d0
.e:	rts

; Z clear = a wipe shown: the race lost, or the start wipe running
cover:	bsr.s	lost
	bne.s	.e
	cmp.w	#NST,STW
	scs	d0
	tst.b	d0
.e:	rts

; the GB's wipes (40_hud.py): a 1 bpp 192x144 bitmap in the cart (its 32 px pattern; CLUT 240 dark, 241 light) at the table's x, linked after the HUD (OBJ3 -> WOBJ, rewritten every
; frame: the OP changes scaled objects), its colours per frame (after update). At the race's start
; (STW < NST, gbmenu's go): WIPES, the pattern fades in from white then slides off to the right. Race
; lost (road.s TOUT frames, then it is left): WIPET, to the TIME OVER / RETRY sign (tools/gbmenus.py wipe)
wipe:	move.w	STW,d0
	cmp.w	#NST,d0
	bcc.s	.lo
	addq.w	#1,STW
	lea	WIPES,a2
	cmp.w	#NST-1,d0
	bne.s	.f
	move.w	#STWOFF,STW		; over (road.s)
	bra.s	.f
.lo:	move.w	TOUT,d0
	subq.w	#1,d0
	cmp.w	#WIPEN,d0
	bcs.s	.in
	move.w	#WIPEN-1,d0
.in:	lea	WIPET,a2
.f:	mulu	#6,d0
	adda.l	d0,a2
	lea	WOT,a0			; WOBJ and its colours staged for olp (the next ISR's start)
	lea	WSTG,a1
	moveq	#5,d1
.co:	move.l	(a0)+,(a1)+
	dbra	d1,.co
	move.w	(a2)+,d1
	cmp.w	#WXFULL,d1		; full cover: the wipe alone in SRC (WOF: the GPU copies it every frame,
	beq.s	.full			; also once hud stops as the race is left), CLUT 254 / 255 (the HUD's, hidden;
	or.w	d1,WSTG+14		; leaving the race blacks 240) ; phrase 1 low word: XPOS
	move.l	#$f005e0,WCAD		; CLUT 240, 241
	lea	OBJ3,a0
	bsr	plc			; the place shown (hud .pl): HUD -> CDOBJ -> WOBJ (the wipe over it)
	bcc.s	.src
	lea	OBJ2,a0
	bra.s	.src
.full:	move.l	#$f005fc,WCAD
	lea	WOF,a0
	moveq	#0,d7
	bra.s	.s2
.src:	moveq	#1,d7
.s2:
	move.w	(a2)+,WCOL
	move.w	(a2)+,WCOL+2
	move.w	#1,WPEND
	lea	SRC,a1
	moveq	#5,d1
.cs:	move.l	(a0)+,(a1)+
	dbra	d1,.cs
	tst.w	d7
	rts

update:	move.w	$214e.w,d0		; this racer's colours (Burnout loads entries 241-255 once)
	mulu	#30,d0
	lea	PALS,a0
	adda.w	d0,a0
	addq.l	#2,a0			; (entry 241: the wipe's, 40_hud.py HUD0)
	lea	$f005e4,a1		; CLUT entry 242
	moveq	#13,d1
.pl:	move.w	(a0)+,(a1)+
	dbra	d1,.pl
	move.w	HELD,d0			; the icon's own 2 colours -> CLUT 254, 255 (40_hud.py ICON)
	and.w	#15,d0
	lsl.w	#2,d0
	lea	ICOLS,a0
	move.l	(a0,d0.w),$f005fc
	bsr	sig			; (drawn by cdstart, unless the race has none)
	bne.s	.e
	moveq	#0,d7			; one value redrawn a frame (tile sets d7), the others at the next
	bsr	face			; ones: all at once, the frame did not fit in 1/60 s
	tst.w	d7
	bne.s	.e
	tst.w	$2152.w			; TIME TRIAL: its clock, no POS / TIME (GB)
	bne.s	.ps
	bsr	ttime
	bra.s	.nt
.ps:	cmp.w	#2,$2152.w		; ENDURANCE, CHAMPIONSHIP: no TIME (GB)
	bcc.s	.po
	bsr	time
	tst.w	d7
	bne.s	.e
.po:	bsr	pos
.nt:	tst.w	d7
	bne.s	.e
	bsr	item
	tst.w	d7
	bne.s	.e
	bsr	ring
	tst.w	d7
	beq	speed
.e:	rts

; this racer's / unit's static part not drawn yet (Z clear): clear the bitmap, draw its tiles (SLIST),
; redraw every value
sig:	moveq	#0,d0
	move.w	$214e.w,d0
	lsl.w	#8,d0
	or.b	$2145.w,d0		; speed unit (gbmenu SPDU: 0 km/h, 1 mph)
	or.l	#$48550000,d0
	cmp.l	SIG,d0
	beq.s	.r
	move.l	d0,SIG
	lea	HB,a0
	move.w	#7680/4-1,d1
	moveq	#0,d0
.cl:	move.l	d0,(a0)+
	dbra	d1,.cl
	moveq	#-1,d0
	move.w	d0,ITEMV
	move.w	d0,FACEV
	move.l	d0,POSV
	move.l	d0,SPDV
	move.w	$214e.w,d0
	add.w	d0,d0
	add.w	$2144.w,d0
	lsl.w	#2,d0
	lea	SLIST,a3
	movea.l	(a3,d0.w),a3		; word n, n x (tile.l, x.w, y.w)
	move.w	(a3)+,d3
	subq.w	#1,d3
.t:	movea.l	(a3)+,a1
	move.w	(a3)+,d0
	move.w	(a3)+,d1
	bsr	tile
	dbra	d3,.t
	moveq	#1,d0
.r:	rts

; the portrait (GB 2e:70c2, every other frame there): face 0 places 1-3 (ENDURANCE: 1st only; TIME
; TRIAL: alone, 1st), 1 4th and below, 2 the last (of LEFT in ENDURANCE) or hit (HURT, road.s: 240
; frames, the first 64 shaken 1 px right 4 frames of 8). FACES: per racer 3 faces x 6 tiles, tile i
; at x 14 + 8 (i % 3), y -1 + 16 (i / 3), drawn over the old face (opaque tiles), then the shake's
; column left over cleared (x 14 shaken, else 38; rows 0-30): no blank frame (hud runs while the OP
; may show the HUD's lines: clearing the whole area first made it blink, user 2026-12-19).
face:	moveq	#0,d2			; shaken
	move.w	HURT,d1
	beq.s	.pl
	tst.w	$c1ab0			; paused: it waits (as the GB)
	bne.s	.h
	subq.w	#1,HURT
.h:	moveq	#2,d0
	cmp.w	#$b0,d1			; GB C52F >= $58, its bit 1
	bcs.s	.dr
	btst	#2,d1
	beq.s	.dr
	moveq	#1,d2
	bra.s	.dr
.pl:	moveq	#0,d0
	move.w	$2152.w,d1
	beq.s	.dr
	moveq	#8,d4			; the racers
	move.w	$6e4c2,d3		; the place
	cmp.w	#2,d1
	bne.s	.ls
	move.w	LEFT,d4
	move.w	EPOS,d3			; ENDURANCE: among the racers left (before the line: the last)
	bne.s	.e1
	move.w	d4,d3
.e1:	cmp.w	#1,d3
	beq.s	.dr
.ls:	moveq	#2,d0
	cmp.w	d4,d3
	beq.s	.dr
	moveq	#0,d0
	cmp.w	#4,d3
	bcs.s	.dr
	moveq	#1,d0
.dr:	move.w	d2,d1
	lsl.w	#8,d1
	or.w	d0,d1
	cmp.w	FACEV,d1
	beq.s	.nx
	move.w	d1,FACEV
	move.w	d2,-(sp)
	move.w	$214e.w,d1
	mulu	#3,d1
	add.w	d0,d1
	mulu	#24,d1
	lea	FACES,a3
	adda.w	d1,a3
	moveq	#14,d4
	add.w	d2,d4			; x
	moveq	#-1,d5			; y
	moveq	#2,d6			; columns left in the row
	moveq	#5,d3
.t:	movea.l	(a3)+,a1
	move.w	d4,d0
	move.w	d5,d1
	bsr	tile
	addq.w	#8,d4
	subq.w	#1,d6
	bpl.s	.n
	moveq	#2,d6
	sub.w	#24,d4
	add.w	#16,d5
.n:	dbra	d3,.t
	lea	HB+38,a0		; not shaken: the column right of the face
	tst.w	(sp)+
	beq.s	.cc
	lea	HB+14,a0		; shaken: the one left of it
.cc:	moveq	#30,d1
.cl:	clr.b	(a0)
	lea	160(a0),a0
	dbra	d1,.cl
.nx:	rts

pos:	cmp.w	#2,$2152.w
	beq.s	.en
	move.w	$6e4c2,d0		; Burnout's player position 1-8 (90_racers.py): FIRST, n/8, LAST
	cmp.w	POSV,d0
	beq.s	.nx
	move.w	d0,POSV
	subq.w	#1,d0
	cmp.w	#7,d0
	bls.s	.ok
	moveq	#7,d0
.ok:	lsl.w	#3,d0
	lea	POSTAB,a3
	adda.w	d0,a3
	movea.l	(a3)+,a1
	moveq	#4,d0
	moveq	#31,d1
	bsr	tile
	movea.l	(a3)+,a1
	moveq	#12,d0
	moveq	#31,d1
	bra	tile
.nx:	rts
; ENDURANCE (GB 2e:705d): "n" "/L" (L racers left), LAST when last of more than one, never FIRST
.en:	move.w	EPOS,d0
	bne.s	.e1
	move.w	LEFT,d0			; before the line: the grid's last
.e1:	tst.w	d0
	beq.s	.nx
	move.w	LEFT,d2
	lsl.w	#8,d2
	or.w	d0,d2
	cmp.w	POSV,d2
	beq.s	.nx
	move.w	d2,POSV
	lsr.w	#8,d2
	cmp.w	#1,d0
	beq.s	.n
	cmp.w	d2,d0
	bne.s	.n
	moveq	#7,d0			; LAST
	bra.s	.ok
.n:	subq.w	#1,d0
	lsl.w	#2,d0
	lea	NTAB,a3
	movea.l	(a3,d0.w),a1
	subq.w	#1,d2
	lsl.w	#2,d2
	lea	STAB,a3
	move.l	(a3,d2.w),-(sp)
	moveq	#4,d0
	moveq	#31,d1
	bsr	tile
	movea.l	(sp)+,a1
	moveq	#12,d0
	moveq	#31,d1
	bra	tile

; GB TIME: from the course's start value (ARCADE: TSTART[slot][difficulty], else 99) -1 per second
; of the race clock; +65 at each CHECK POINT and TIME 0 = race lost: road.s
time:	move.l	CLOCK,d0
	tst.w	$c1b1e			; start not given yet (the clock runs during the countdown)
	bne.s	.pre
	tst.l	d0
	bne.s	.run
.pre:	moveq	#99,d1			; before the start
	tst.w	$2146.w			; ARCADE challenge in progress (gbmenu)
	beq.s	.t0
	move.w	$2052.w,d1
	mulu	#3,d1
	add.w	$204a.w,d1
	lea	TSTART,a0
	move.b	(a0,d1.w),d1
	and.w	#$ff,d1
.t0:	move.w	d1,TLEFT
	clr.w	LSEC
	clr.w	LLAP
	bra.s	.sh
.run:	tst.w	RESULT.w			; frozen after the line (GB)
	bne.s	.sh
	divu	#100,d0
.tl:	cmp.w	LSEC,d0
	bls.s	.lp
	addq.w	#1,LSEC
	tst.w	TLEFT
	beq.s	.tl
	subq.w	#1,TLEFT
	bra.s	.tl
.lp:					; (+65 at the CHECK POINTs: road.s)
.sh:	move.w	TLEFT,d0
	cmp.w	TIMEV,d0
	beq.s	.nx
	move.w	d0,TIMEV
	ext.l	d0
	divu	#10,d0
	move.l	d0,d3
	lsl.w	#2,d0
	lea	TENS,a0
	movea.l	(a0,d0.w),a1
	moveq	#33,d0
	moveq	#31,d1
	bsr	tile
	swap	d3
	lsl.w	#2,d3
	lea	UNITS,a0
	movea.l	(a0,d3.w),a1
	moveq	#41,d0
	moveq	#31,d1
	bra	tile
.nx:	rts

; TIME TRIAL clock (GB 2e:713a: C530:C531 counting up, MM:SS at x 4 12, colon 20, 28 36, y 31): GB
; seconds = 64 frames (road.s TTF: VBlanks since the start), at most 99:59; frozen at the line
; (RESULT set; road.s keeps TIMEV as the time)
ttime:	tst.w	RESULT.w
	bne	.nx
	move.l	TTF,d0
	lsr.l	#6,d0
	cmp.l	#5999,d0
	bls.s	.sh
	move.w	#5999,d0
.sh:	cmp.w	TIMEV,d0
	beq.s	.nx
	move.w	d0,TIMEV
	and.l	#$ffff,d0
	divu	#60,d0
	move.l	d0,d6			; seconds << 16 | minutes
	moveq	#4,d5
	bsr.s	.two
	lea	TTCOL,a1
	moveq	#20,d0
	moveq	#31,d1
	bsr	tile
	swap	d6
	moveq	#28,d5
.two:	moveq	#0,d0			; d6.w 0-99 at x d5, d5 + 8
	move.w	d6,d0
	divu	#10,d0
	move.l	d0,d3
	lsl.w	#2,d0
	lea	TTDIG,a0
	movea.l	(a0,d0.w),a1
	move.w	d5,d0
	moveq	#31,d1
	bsr	tile
	swap	d3
	lsl.w	#2,d3
	lea	TTDIG,a0
	movea.l	(a0,d3.w),a1
	move.w	d5,d0
	addq.w	#8,d0
	moveq	#31,d1
	bra	tile
.nx:	rts

; speed: Burnout's (racer 0 +$0c, ~3370 at full speed) x KMHK[unit] / 1024 (148 km/h, 92 mph)
speed:	move.l	SPEED,d0
	bpl.s	.pp
	moveq	#0,d0
.pp:	cmp.l	#$ffff,d0
	bls.s	.qq
	move.l	#$ffff,d0
.qq:	move.w	$2144.w,d1
	add.w	d1,d1
	lea	KMHK,a0
	mulu	(a0,d1.w),d0
	moveq	#10,d1
	lsr.l	d1,d0
	cmp.l	#999,d0
	bls.s	.rw
	move.l	#999,d0
.rw:	cmp.w	SPDV,d0
	beq.s	.nx
	move.w	d0,SPDV
	moveq	#2,d4			; units, tens, hundreds from x 128 to 112
	move.w	#128,d5
.dg:	divu	#10,d0
	move.l	d0,d3
	swap	d3
	lsl.w	#2,d3
	lea	SPD,a0
	movea.l	(a0,d3.w),a1
	move.w	d0,-(sp)
	move.w	d5,d0
	moveq	#32,d1
	bsr	tile
	move.w	(sp)+,d0
	ext.l	d0
	subq.w	#8,d5
	dbra	d4,.dg
.nx:	rts

; BONUS value: the held item's icon (ITEMT: 2 tiles per item 0-15; 0 = "00") at (71,12) (79,12)
item:	move.w	HELD,d0
	and.w	#15,d0
	cmp.w	ITEMV,d0
	beq.s	.nx
	move.w	d0,ITEMV
	lsl.w	#3,d0
	lea	ITEMT,a3
	adda.w	d0,a3
	movea.l	(a3)+,a1
	moveq	#71,d0
	moveq	#12,d1
	bsr	tile
	movea.l	(a3)+,a1
	moveq	#79,d0
	moveq	#12,d1
	bra	tile
.nx:	rts

; the lightning's bolt d0 = road.s BOLTV (GB 01:4555): both images into CDB once (CDV = $100: count
; draws the next race's countdown again), BSTG = BOT[d0 + 3] (CDOBJ for olp: the OP changes scaled
; objects as it shows them, rewritten before each display), its blues in CLUT 240 / 241 (40_hud.py bolt)
bolt:	cmp.w	#$100,CDV
	beq.s	.in
	move.w	#$100,CDV
	lea	BIMG,a1
	lea	CDB,a2
	move.w	#BLEN/4-1,d1
.cp:	move.l	(a1)+,(a2)+
	dbra	d1,.cp
.in:	addq.w	#3,d0
	mulu	#24,d0
	lea	BOT,a2
	adda.w	d0,a2
	lea	BSTG,a1
	moveq	#5,d1
.c:	move.l	(a2)+,(a1)+
	dbra	d1,.c
	move.w	#1,BPEND
	move.l	#BCOL,$f005e0
	rts

; C set = the place's image shown: the line passed (road.s RESULT) in places 1-3, d0 = place - 1;
; never in TIME TRIAL ($2152 = 0: the GB shows none there)
plc:	move.w	RESULT.w,d0
	subq.w	#1,d0
	tst.w	$2152.w			; (C clear)
	beq.s	.e
	cmp.w	#3,d0
.e:	rts

; the place's image at the line, d0 = place - 1 (GB, from the line to the wipe; 40_hud.py places): the 3
; images into CDB once (CDV = $200), BSTG = POT[d0] (CDOBJ for olp), POTW[d0] (linked to WOBJ) once
; the wipe runs (road.s TOUT)
place:	cmp.w	#$200,CDV
	beq.s	.in
	move.w	#$200,CDV
	lea	PIMG,a1
	lea	CDB,a2
	move.w	#PLEN/4-1,d1
.cp:	move.l	(a1)+,(a2)+
	dbra	d1,.cp
.in:	mulu	#24,d0
	lea	POT,a2
	tst.w	TOUT
	beq.s	.st
	lea	POTW,a2
.st:	adda.w	d0,a2
	lea	BSTG,a1
	moveq	#5,d1
.c:	move.l	(a2)+,(a1)+
	dbra	d1,.c
	move.w	#1,BPEND
	rts

; countdown frame CDF (then CDF + 1): CDSEQ's image -> BSTG (CDOBJ for olp); N set: none
count:	move.w	CDF,d0
	addq.w	#1,CDF
	lea	CDSEQ,a0
	move.b	(a0,d0.w),d0
	ext.w	d0
	bmi.s	.e
	mulu	#24,d0
	lea	CDIMG,a2
	adda.w	d0,a2
	lea	BSTG,a1
	moveq	#5,d0
.c:	move.l	(a2)+,(a1)+
	dbra	d0,.c
	move.w	#1,BPEND
.e:	rts

; LAP ring: race progress, 40 frames: ((lap + distance / lap length) * 40) / laps
ring:	moveq	#0,d0
	move.w	LAP,d1
	bmi.s	.kk
	mulu	#40,d1
	move.l	DIST,d0
	bpl.s	.dp
	moveq	#0,d0
.dp:	lsr.l	#4,d0
	mulu	#40,d0
	move.l	$20c4.w,d2
	lsr.l	#4,d2
	beq.s	.kk
	divu	d2,d0
	bvs.s	.kk
	and.l	#$ffff,d0
	add.l	d1,d0
	move.w	$2058.w,d2
	beq.s	.kk
	divu	d2,d0
	and.l	#$ffff,d0
.kk:	cmp.w	#39,d0
	bls.s	.cc
	moveq	#39,d0
.cc:	cmp.w	RINGV,d0
	beq.s	.nx
	move.w	d0,RINGV
	lsl.w	#5,d0
	lea	RINGTAB,a3
	adda.w	d0,a3
	moveq	#0,d4			; tile i at (120 + 8 (i & 3), 16 (i >> 2))
.t:	movea.l	(a3)+,a1
	move.w	d4,d0
	and.w	#3,d0
	lsl.w	#3,d0
	add.w	#120,d0
	move.w	d4,d1
	lsr.w	#2,d1
	lsl.w	#4,d1
	bsr.s	tile
	addq.w	#1,d4
	cmp.w	#8,d4
	bne.s	.t
.nx:	rts

; a1 = 8x16 tile (bytes), d0 = GB x, d1 = GB y (>= -15, rows above 0 skipped): opaque copy
tile:	lea	HB,a2
	moveq	#1,d7			; (update: drawn)
	moveq	#15,d2
	tst.w	d1
	bpl.s	.yy
	add.w	d1,d2
	neg.w	d1
	lsl.w	#3,d1
	adda.w	d1,a1
	moveq	#0,d1
.yy:	mulu	#160,d1
	add.w	d0,d1
	adda.l	d1,a2
	btst	#0,d1
	bne.s	.rw
.rl:	move.l	(a1)+,(a2)+		; even x
	move.l	(a1)+,(a2)+
	lea	152(a2),a2
	dbra	d2,.rl
	rts
.rw:	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	move.b	(a1)+,(a2)+
	lea	152(a2),a2
	dbra	d2,.rw
	rts
