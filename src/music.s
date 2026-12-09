; GB music (tools/gbmusic.py streams, patches/60_music.py) on Burnout's DSP mixer: every VBlank the
; GB's 4 sound channels drive DSP voices 0-3 (its song sequencer is off: 60_music.py).
; MENU = 0: the race (first in the $c268 chain, then road.s), tune = slot $2052;
; jingles (JSONGS, GB bank $20 songs): 3 from the race's first frame until the start ($c1b1e 0),
; then the tune from its start; the others asked by road.s (JING): the tune's place and channels
; are kept, the jingle plays, at its end (loop point 1) the tune goes on (GB 0:00e1 / $400c).
; MENU = 1: the menus (gbmenu's ISR through MUSV), song = MSONG; menuin (title module $846e, before
; gbmenu) swaps the title's DSP program for the race's, menuout (title $a3a4, gbmenu's way out) back.
; Symbols: SONGS, JSONGS (per song (.l stream, .l loop point)), CHT (per channel, 260 bytes: .l step table
; indexed by f, 32 x (.l sample start, .l loop length) indexed by sel), VOL (16 words: voice volume
; per GB volume), MDRAW (race: road.s, the next in the $c268 chain), DSPIMG / DSPLEN (menus: the race module's DSP program, patched), GBMENU.
; Race effects (SFXS, GB bank $20 effects: per frame the channels each holds, vol $ff = not held)
; asked by road.s (SFXQ) and the countdown (CDF); ETAB: the engine's wave per GB racer id.
	.68000
	.include	"ram.inc"
	.org	0
SPEED	equ	RBASE+$0c		; the player's speed (racer 0 +$0c; RBASE: 90_racers.py)
VOICE	equ	$f1bbb8			; DSP voices, $80 each: +0 .l pointer (long-aligned), +4 end, +8 loop
					; length, +$c step 16.16, +$10 fraction | byte shift, +$14 volume, +$18 pan
	.if	MENU
MV	equ	MMV
	.else
MV	equ	RMV			; (zero at each race)
	.endif
MPTR	equ	MV			; .l next frame in the stream
MCH	equ	MV+4			; 4 x .l channel: vol << 16 | sel << 11 | f
MLOOP	equ	MV+20			; .l the stream's loop point (0: nothing played yet; 1: a jingle's end)
MCUR	equ	MV+24			; .w menus: the tune playing
MSAVE	equ	MV+24			; .l race: the tune's next frame while a jingle plays (0 = its start)
MSCH	equ	MV+28			; 16 bytes race: its channels
EJ	equ	MV+48			; .b race: the engine's jitter (GB C32F)
SPTR	equ	SFXV			; .l race: the effect's next frame (0 = none)
SCH	equ	SFXV+4			; 4 x .l race: its channels (vol $ff: not held, the tune's / engine's)
JACT	equ	MV+46			; .w race: the jingle playing (0 = the tune); JING = MV+44 (ram.inc)

	.if	MENU
	bra.w	music			; +0
	bra.w	menuin			; +4
	bra.w	menuout			; +8
	.endif
music:	movem.l	d0-d4/a0-a4,-(sp)
	.if	MENU
	moveq	#0,d0			; music volume as the title's ISR sets it (gbmenu replaces that ISR)
	move.w	$2090.w,d0
	and.w	$2044.w,d0
	move.l	d0,$208c.w
	move.w	MSONG.w,d0
	cmp.w	MCUR,d0
	beq.s	.same
	move.w	d0,MCUR
	bmi	.mute0
	lsl.w	#3,d0
	lea	SONGS,a3
	move.l	(a3,d0.w),MPTR		; from its start
	move.l	4(a3,d0.w),MLOOP
.same:	tst.w	d0
	bmi	.mute0
	.else
	move.w	$2052.w,d0
	lsl.w	#3,d0
	lea	SONGS,a3
	adda.w	d0,a3			; the tune (.l stream, .l loop point)
	lea	SCH,a4
	move.w	JING,d0
	beq.s	.nj
	clr.w	JING
	bsr	jstart
.nj:	tst.l	MLOOP			; the race's first frame: the start jingle
	bne.s	.st
	moveq	#3,d0
	bsr	jstart
	clr.l	SPTR			; no effect (the RAM is not the race module's: set here)
	bsr	sfree
.st:	cmp.w	#3,JACT			; ... until the start (Burnout's flag) and the flag's beep, then the
	bne.s	.go			; tune (GB 01:409d: 6 frames after that beep; here the next frame:
	tst.w	$c1b1e			; CDF stops at NCD = the beep's + 1)
	bne.s	.go
	move.w	CDF,d0
	cmp.w	BEEPS+6(pc),d0
	bls.s	.go
	bsr	resume
.go:	tst.w	$c1ab0			; paused (Burnout's flag): silent, the stream waits
	bne	.mute
	move.w	CDF,d0			; the countdown: GB effect 0 27 frames after each digit, 1 after the
	lea	BEEPS(pc),a0		; start's (PyBoy: 01:40cf)
	moveq	#3,d1
.bp:	cmp.w	(a0)+,d0
	dbeq	d1,.bp
	bne.s	.sq
	move.w	#$100,d0
	tst.w	d1
	bne.s	.b1
	addq.w	#1,d0			; the last: 1
.b1:	move.w	d0,SFXQ
.sq:	move.w	SFXQ,d0			; an effect asked: it replaces the one playing (shortcut: the GB's
	beq.s	.sp			; per channel priorities, 20:7d6e byte 4, not kept)
	clr.w	SFXQ
	and.w	#$ff,d0
	lsl.w	#3,d0
	lea	SFXS,a0
	move.l	(a0,d0.w),SPTR
	bsr	sfree
.sp:	move.l	SPTR,d0
	beq.s	.tu
	movea.l	d0,a0
	move.b	(a0)+,d1
	cmp.b	#$ff,d1
	bne.s	.sr
	clr.l	SPTR			; its end: the channels back
	bsr	sfree
	bra.s	.tu
.sr:	movea.l	a4,a1
	bsr	rdfr
	move.l	a0,SPTR
.tu:
	.endif
	movea.l	MPTR,a0
.fr:	move.b	(a0)+,d1		; bit c = channel c changed
	cmp.b	#$ff,d1
	bne.s	.rec
	move.l	MLOOP,d0		; the end: back to the loop point
	.if	MENU=0
	cmp.l	#1,d0			; a jingle's end: the tune goes on
	bne.s	.lp
	bsr	resume
	movea.l	MPTR,a0
	bra.s	.fr
.lp:
	.endif
	movea.l	d0,a0
	move.b	(a0)+,d1
.rec:	lea	MCH,a1
	bsr	rdfr
	move.l	a0,MPTR
	lea	MCH,a1
	lea	VOICE,a2
	lea	CHT,a3
	moveq	#3,d2
.v:	move.l	(a1)+,d3
	.if	MENU=0
	move.l	(a4)+,d0		; held by the effect: its state
	swap	d0
	cmp.b	#$ff,d0
	beq.s	.ne
	swap	d0
	move.l	d0,d3
	bra.s	.ve
.ne:	cmp.w	#1,d2			; GB channel 3: the GB race's effects hold it (the tunes' part there,
	bne.s	.ve			; 3 repeated notes, is never heard): the engine
	bsr	engine
.ve:
	.endif
	move.l	d3,d0
	swap	d0			; vol
	moveq	#0,d1
	move.b	d0,d1
	beq.s	.off
	add.w	d1,d1
	lea	VOL,a0
	move.w	(a0,d1.w),d1
	move.l	d1,$14(a2)
	move.l	#$8000,$18(a2)		; centre (GB panning not kept)
	movea.l	(a3),a0
	move.w	d3,d1
	and.w	#$7ff,d1
	add.w	d1,d1
	add.w	d1,d1
	move.l	(a0,d1.w),$c(a2)	; step of f
	move.w	d3,d0
	lsr.w	#8,d0
	and.w	#$f8,d0			; sel x 8
	lea	4(a3,d0.w),a0		; this sel's sample (start, loop length)
	move.l	(a2),d1			; pointer - start below 2 x length: on it. The DSP writes the pointer
	sub.l	(a0),d1			; back at the end of its pass, undoing one set during it: set again
	move.l	4(a0),d4		; at the next frame.
	add.l	d4,d4
	cmp.l	d4,d1
	bcs.s	.nx
	move.l	(a0)+,d1
	move.l	(a0),d4
	move.l	d4,8(a2)
	add.l	d1,d4
	move.l	d4,4(a2)		; end = start + length
	moveq	#24,d4
	move.l	d4,$10(a2)		; from the long's first byte
	move.l	d1,(a2)
	bra.s	.nx
.off:	clr.l	$14(a2)
.nx:	lea	$80(a2),a2
	lea	260(a3),a3
	dbra	d2,.v
	bra.s	.out
.mute:
.mute0:	lea	VOICE+$14,a2
	moveq	#3,d2
.m:	clr.l	(a2)
	lea	$80(a2),a2
	dbra	d2,.m
.out:	movem.l	(sp)+,d0-d4/a0-a4
	.if	MENU
	rts
	.else
	jmp	MDRAW

; d0 = jingle (GB song): the tune's place and channels kept (not when it replaces a jingle)
jstart:	tst.w	JACT
	bne.s	.k
	move.l	MPTR,MSAVE
	lea	MCH,a0
	lea	MSCH,a1
	moveq	#3,d1
.c:	move.l	(a0)+,(a1)+
	dbra	d1,.c
.k:	move.w	d0,JACT
	lsl.w	#3,d0
	lea	JSONGS,a0
	adda.w	d0,a0
	move.l	(a0)+,MPTR
	move.l	(a0),MLOOP
	rts

; the GB's engine (20:4c43, PyBoy): f = C334 x 8 + (C32F & $7f), C32F = (C32F + $18) ^ $4c every
; frame; C334 = (C1D1 + the speed C1D3) / 4 (01:4063; C1D1 stayed 0: not kept); wave ESEL, level
; 100 %; from the countdown (GB: 5 frames before the "3") to the line (GB: silent at the finish)
; -> d3 (channel state, 0 = silent); d0-d1 used
engine:	moveq	#0,d3
	cmp.w	#$7fff,CDF
	beq.s	.no
	tst.w	RESULT
	bne.s	.no
	move.b	EJ,d0
	addi.b	#$18,d0
	eori.b	#$4c,d0
	move.b	d0,EJ
	and.w	#$7f,d0
	move.l	SPEED,d1		; Burnout units (< 65536) -> GB speed / 4
	mulu	#10,d1
	divu	#4*SPK,d1
	and.w	#$ff,d1
	lsl.w	#3,d1
	add.w	d1,d0
	and.w	#$7ff,d0
	move.w	d0,d3
	moveq	#1,d0			; GB racer id (1 - car) & 7: its engine's wave (01:4681)
	sub.w	$214e.w,d0
	and.w	#7,d0
	lea	ETAB,a0
	move.b	(a0,d0.w),d0
	lsl.w	#8,d0
	lsl.w	#3,d0
	or.w	d0,d3
	or.l	#15<<16,d3
.no:	rts

; a4 = SCH: no channel held
sfree:	move.l	#$ff0000,d0
	move.l	d0,(a4)
	move.l	d0,4(a4)
	move.l	d0,8(a4)
	move.l	d0,12(a4)
	rts

BEEPS:	dc.w	27,89,151,213		; CDF of the countdown's effects (GB frames 774 .. 960, the "3" at 747)

; a3 = the tune: back to its place (0 = its start) and channels
resume:	clr.w	JACT
	move.l	4(a3),MLOOP
	lea	MSCH,a0
	lea	MCH,a1
	moveq	#3,d1
.c:	move.l	(a0)+,(a1)+
	dbra	d1,.c
	move.l	MSAVE,d0
	bne.s	.has
	move.l	(a3),d0
.has:	move.l	d0,MPTR
	rts
	.endif

; a0 = a stream frame past its mask d1, a1 = its 4 channels: the changed ones read -> a0 = the next
rdfr:	moveq	#3,d2
.r:	lsr.b	#1,d1
	bcc.s	.n
	moveq	#0,d3
	move.b	(a0)+,d3
	swap	d3
	move.b	(a0)+,d3
	lsl.w	#8,d3
	move.b	(a0)+,d3
	move.l	d3,(a1)
.n:	addq.l	#4,a1
	dbra	d2,.r
	rts

	.if	MENU
; the title's DSP program stops itself (as the title does, $85d8), the race's starts (as the race
; module does, $ddc2 / $85da), silent until gbmenu sets MSONG
menuin:	move.l	#-1,$f1bbe0
.wt:	move.l	$f1a114,d0
	btst	#0,d0
	bne.s	.wt
	move.l	$f1a100,d0		; its timer interrupts off
	and.b	#$3f,d0
	move.l	d0,$f1a100
	lea	$f1b000,a0
	lea	DSPIMG,a1
	move.w	#DSPLEN/4-1,d0
.c:	move.l	(a1)+,(a0)+
	dbra	d0,.c
	move.w	#-1,MSONG.w
	move.w	#-1,MCUR
	lea	music(pc),a0
	move.l	a0,MUSV.w
	move.l	#$f1ba58,$f1a110	; D_PC
	move.l	#1,$f1a114		; go
	jmp	GBMENU

; the race's DSP program stops itself ($f1bb80, as the race module does at its end), the title's
; comes back (title module $9ce6 copies it, started as at $865e), then the replaced instruction
menuout:
	move.l	#-1,$f1bb80
.wt:	move.l	$f1a114,d0
	btst	#0,d0
	bne.s	.wt
	jsr	$9ce6
	move.l	#$f1ba6a,$f1a110
	move.l	#1,$f1a114
	move.l	#$97dc,$209e.w
	jmp	$a3ac
	.endif
