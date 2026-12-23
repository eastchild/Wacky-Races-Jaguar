; The GB's sound driver on the 68000: interface + GB APU model, included first by the generated
; build/ghx20.s / ghx21.s (tools/ghx68.py translation of the GHX Sound Engine of GB bank $20 / $21,
; patches/60_music.py). Callers set a4 = the bank's image in the cart - $4000 and a5 = the
; driver's 512-byte RAM block + $3e00; every entry keeps all registers.
;   +0  init: d0.b = song (GB 0:00d2: A = song, C = 0)
;   +4  frame: the driver's frame update (GB 0:008f -> $4003), then the APU model's channels ->
;       4 longs at a1 (vol << 16 | sel << 11 | f, as tools/gbmusic.py's streams: music.s)
;   +8  save: the tune kept (GB 0:00e1 -> $400c; the driver resumes it at a jingle's end)
;   +12 reset: the block cleared, the driver's init ($4006), the APU model's power-on state
; APU model = tools/gbmusic.py sim(): envelopes 64 Hz, lengths 256 Hz, stepped once per frame
; after the driver's writes (16.16 time units: one GB frame = 70224 / 65536 of an envelope step).
; Symbols: WAVES (the wave RAMs heard, 16 bytes each: tools/gbmusic.py waves.bin), NW (their count).
BLK0	equ	-$3e00			; block start (a5): GB WRAM $c200-$c33f at +0
AIO	equ	$140			; APU registers $ff10-$ff3f (ghx68.py IOOFF), $ffff at +$170
ADAC	equ	$172			; .b wave channel's DAC (NR30 bit 7)
ALVL	equ	$173			; .b wave level (NR32 bits 5-6)
AWAVE	equ	$174			; .b wave RAM loaded: index in WAVES
ANR51	equ	$175			; .b panning (only "both sides off" mutes: mono)
AWMISS	equ	$176			; .w wave loads not found in WAVES (tools/ghxtest.py: 0)
ACH	equ	$180			; 4 channels x 32 bytes:
CFREQ	equ	0			; .w 11-bit frequency (noise: NR43)
CDUTY	equ	2			; .b
CENV	equ	3			; .b NRx2
CVOL	equ	4			; .b current volume
CPER	equ	5			; .b envelope period
CUP	equ	6			; .b envelope direction
CON	equ	7			; .b
CT	equ	8			; .l envelope time (16.16 steps)
CLN	equ	12			; .l length left (16.16 1/256 s)
CLE	equ	16			; .b length enabled

	bra.w	ghxa_init
	bra.w	ghxa_frame
	bra.w	ghxa_save
	bra.w	ghxa_reset

ghxa_init:
	movem.l	d0-d7/a0-a3,-(sp)
	moveq	#0,d1			; C = 0 (the song header: GB 0:00d2 callers, $cadd 0 in races)
	bsr	ghx_init
	movem.l	(sp)+,d0-d7/a0-a3
	rts

ghxa_frame:
	movem.l	d0-d7/a0-a3,-(sp)
	move.l	a1,-(sp)
	bsr	ghx_update
	movea.l	(sp)+,a1
	bsr	apuframe
	movem.l	(sp)+,d0-d7/a0-a3
	rts

ghxa_save:
	movem.l	d0-d7/a0-a3,-(sp)
	bsr	ghx_save
	movem.l	(sp)+,d0-d7/a0-a3
	rts

ghxa_reset:
	movem.l	d0-d7/a0-a3,-(sp)
	lea	BLK0(a5),a0
	move.w	#512/4-1,d0
.clr:	clr.l	(a0)+
	dbra	d0,.clr
	move.b	#$ff,ANR51+BLK0(a5)		; (sim: NR51 $ff, duties 2 at power-on)
	lea	ACH+BLK0(a5),a0
	moveq	#3,d0
.du:	move.b	#2,CDUTY(a0)
	lea	32(a0),a0
	dbra	d0,.du
	bsr	ghx_reset
	movem.l	(sp)+,d0-d7/a0-a3
	rts

; d5.b = register ($10-$26), d0.b = value written; d0-d4 kept (d5-d7, a0-a1 used: the translation's
; scratch). A jump table (~10 writes a frame: a divu and a movem each cost 1 ms)
apuw:	and.w	#$ff,d5
	lsl.w	#2,d5
	lea	apuj(pc),a1
	move.w	2-$40(a1,d5.w),d7
	lea	(a5,d7.w),a0		; its channel
	move.w	-$40(a1,d5.w),d7
	jmp	(a1,d7.w)

CH0	equ	ACH+BLK0
	.macro	row
	dc.w	\1-apuj,32*\2+CH0	; (rmac: no precedence, left to right)
	.endm
apuj:	row	awno,0			; $10: sweep, never used
	row	awlen,0
	row	awenv,0
	row	awlo,0
	row	awhi,0
	row	awno,1
	row	awlen,1
	row	awenv,1
	row	awlo,1
	row	awhi,1
	row	awdac,2
	row	awln3,2
	row	awlvl,2
	row	awlo,2
	row	awhi3,2
	row	awno,3
	row	awln4,3
	row	awenv,3
	row	awnz,3
	row	awhi4,3
	row	awno,0			; $24 NR50: always $77
	row	awpan,0
	row	awno,0

awpan:	move.b	d0,ANR51+BLK0(a5)
awno:	rts
awdac:	move.b	d0,d6			; NR30
	lsr.b	#7,d6
	move.b	d6,ADAC+BLK0(a5)
	and.b	d6,CON(a0)
	rts
awlen:	move.b	d0,d6			; NR11, NR21: duty, length
	lsr.b	#6,d6
	move.b	d6,CDUTY(a0)
awln4:	moveq	#63,d6			; NR41
	and.w	d0,d6
	moveq	#64,d7
	bra.s	awl
awln3:	moveq	#0,d6			; NR31
	move.b	d0,d6
	move.w	#256,d7
awl:	sub.w	d6,d7
	swap	d7
	clr.w	d7
	move.l	d7,CLN(a0)
	rts
awlvl:	move.b	d0,d6			; NR32
	lsr.b	#5,d6
	and.b	#3,d6
	move.b	d6,ALVL+BLK0(a5)
	rts
awenv:	move.b	d0,CENV(a0)		; NR12, NR22, NR42
	moveq	#-8,d6
	and.b	d0,d6
	bne.s	.e
	clr.b	CON(a0)			; DAC off
.e:	rts
awlo:	move.b	d0,CFREQ+1(a0)		; frequency low
	rts
awnz:	moveq	#0,d6			; NR43
	move.b	d0,d6
	move.w	d6,CFREQ(a0)
	rts
awhi3:	moveq	#2,d5
	bra.s	awh
awhi:	moveq	#0,d5			; (trig: any but the wave channel)
awh:	moveq	#7,d6			; frequency high, length enable, trigger
	and.b	d0,d6
	move.b	d6,CFREQ(a0)
	bra.s	awt
awhi4:	moveq	#3,d5
awt:	move.b	d0,d6
	lsr.b	#6,d6
	and.b	#1,d6
	move.b	d6,CLE(a0)
	tst.b	d0
	bmi	trig
	rts

; d5 = NRx4 register: `set 7,(hl)` (trigger only: the logs' $100)
apuwt:	movem.l	d1/d6-d7/a0,-(sp)
	and.l	#$ff,d5
	sub.w	#$14,d5
	divu	#5,d5
	lea	ACH+BLK0(a5),a0
	move.w	d5,d7
	lsl.w	#5,d7
	adda.w	d7,a0
	bsr.s	trig
	movem.l	(sp)+,d1/d6-d7/a0
	rts

; a0 = channel, d5.w = its number: trigger
trig:	cmp.w	#2,d5
	bne.s	.env
	move.b	ADAC+BLK0(a5),CON(a0)
	bra.s	.len
.env:	move.b	CENV(a0),d7
	moveq	#0,d6
	move.b	d7,d6
	and.b	#$f8,d6
	sne	d6
	and.b	#1,d6
	move.b	d6,CON(a0)
	moveq	#0,d6
	move.b	d7,d6
	lsr.b	#4,d6
	move.b	d6,CVOL(a0)
	move.b	d7,d6
	lsr.b	#3,d6
	and.b	#1,d6
	move.b	d6,CUP(a0)
	and.b	#7,d7
	move.b	d7,CPER(a0)
	clr.l	CT(a0)
.len:	tst.l	CLN(a0)
	bgt.s	.ok
	move.l	#64<<16,CLN(a0)
	cmp.w	#2,d5
	bne.s	.ok
	move.l	#256<<16,CLN(a0)
.ok:	rts

; DE (d2) = the 16 wave RAM bytes (GB ROM) -> WAVE = their index in WAVES; DE, HL += 16, A = the last
apuwave:
	movem.l	d1/d4-d7/a0-a2,-(sp)
	lea	(a4,d2.w),a1
	lea	WAVES,a0
	moveq	#0,d6			; index
.wl:	cmp.w	#NW,d6
	bcc.s	.miss
	movea.l	a1,a2
	moveq	#15,d7
.c:	cmpm.b	(a0)+,(a2)+
	dbne	d7,.c
	beq.s	.hit
	adda.w	d7,a0			; the rest of this entry (d7 bytes left after the mismatch)
	addq.w	#1,d6
	bra.s	.wl
.miss:	addq.w	#1,AWMISS+BLK0(a5)
	moveq	#0,d6
.hit:	move.b	d6,AWAVE+BLK0(a5)
	move.b	15(a1),d0
	movem.l	(sp)+,d1/d4-d7/a0-a2
	add.w	#16,d2
	add.w	#16,d3
	rts

; the channels' state -> 4 longs at a1, then the frame's time (sim(): row first, then envelopes, lengths)
apuframe:
	lea	ACH+BLK0(a5),a0
	moveq	#0,d5			; channel
.ch:	moveq	#0,d1			; volume
	tst.b	CON(a0)
	beq.s	.v
	move.b	CVOL(a0),d1
	cmp.w	#2,d5
	bne.s	.v
	moveq	#0,d1
	move.b	ALVL+BLK0(a5),d1
	lea	lvls(pc),a2
	move.b	(a2,d1.w),d1
.v:	move.b	ANR51+BLK0(a5),d6		; muted when both sides are off
	move.b	d6,d7
	lsr.b	#4,d7
	or.b	d7,d6
	btst	d5,d6
	bne.s	.pan
	moveq	#0,d1
.pan:	moveq	#0,d0
	tst.b	d1
	beq.s	.out
	moveq	#0,d7			; sel: duty (channels 1-2), wave (3), NR43 bit 3 (noise)
	move.b	CDUTY(a0),d7
	cmp.w	#2,d5
	bcs.s	.sel
	move.b	AWAVE+BLK0(a5),d7
	cmp.w	#2,d5
	beq.s	.sel
	move.w	CFREQ(a0),d7
	lsr.w	#3,d7
	and.w	#1,d7
.sel:	move.w	d1,d0
	swap	d0
	lsl.w	#8,d7
	lsl.w	#3,d7
	move.w	CFREQ(a0),d6
	and.w	#$7ff,d6
	or.w	d6,d7
	move.w	d7,d0
.out:	move.l	d0,(a1)+
	lea	32(a0),a0
	addq.w	#1,d5
	cmp.w	#4,d5
	bcs.s	.ch
; time
	lea	ACH+BLK0(a5),a0
	moveq	#0,d5
.t:	tst.b	CON(a0)
	beq.s	.nx
	cmp.w	#2,d5
	beq.s	.len
	moveq	#0,d6
	move.b	CPER(a0),d6
	beq.s	.len
	swap	d6			; period << 16
	move.l	CT(a0),d7
	add.l	#70224,d7		; 64 Hz / (4194304 / 70224 Hz) in 16.16
.e:	cmp.l	d6,d7
	bcs.s	.e2
	sub.l	d6,d7
	move.b	CVOL(a0),d0
	tst.b	CUP(a0)
	beq.s	.dn
	cmp.b	#15,d0
	beq.s	.e
	addq.b	#1,d0
	move.b	d0,CVOL(a0)
	bra.s	.e
.dn:	tst.b	d0
	beq.s	.e
	subq.b	#1,d0
	move.b	d0,CVOL(a0)
	bra.s	.e
.e2:	move.l	d7,CT(a0)
.len:	tst.b	CLE(a0)
	beq.s	.nx
	tst.b	CON(a0)
	beq.s	.nx
	sub.l	#280896,CLN(a0)		; 256 Hz per frame in 16.16
	bgt.s	.nx
	clr.b	CON(a0)
.nx:	lea	32(a0),a0
	addq.w	#1,d5
	cmp.w	#4,d5
	bcs.s	.t
	rts
lvls:	dc.b	0,15,7,3		; wave channel volume per NR32 level
