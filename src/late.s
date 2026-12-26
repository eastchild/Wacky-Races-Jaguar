; Race VBlank ISRs (1P $8b10, 2P $8d10, TIME TRIAL $8f60) when a frame is over 1/60 s (jagemu; Virtual
; Jaguar has neither bus priorities nor a GPU restarted in an interrupt): patches/50_road.py.
; While a video interrupt is pending the 68000 has the bus priority and starves the GPU it waits for:
; each turn of a wait takes it off (MISS) and writes INT2 (priority back to normal). The ISR's end
; then runs the ISR again, as the pending interrupt would (never skipped: the OP list is used up at
; each field, a field without a new one is black).
	.68000
	.include	"ram.inc"
	.org	0
OBF	equ	$f00026
G_FLAGS	equ	$f02100
G_CTRL	equ	$f02114
INT1	equ	$f000e0
INT2	equ	$f000e2
OWED	equ	RVARS+184		; .w ISR ends whose sound is due
MISS	equ	RVARS+186		; .b a video interrupt taken off: the ISR again
SBUSY	equ	RVARS+187		; .b the sound running
	bra.w	w0			; +0 .. +12: wait for a GPU flag
	bra.w	w1
	bra.w	w2
	bra.w	w3
	bra.w	gstop			; +16: the ISR's start: stop the GPU, G_FLAGS
	bra.w	end			; +20: jmp: the ISR's end
SNDP:	dc.l	0			; +24: music.s (60_music.py)
	bra.w	curve			; +28: jmp from $9c9c

w0:	bsr.s	vb
	move.l	$c1b3c,d0
	beq.s	w0
	rts
w1:	bsr.s	vb
	move.l	$c1af0,d0
	beq.s	w1
	rts
w2:	bsr.s	vb
	move.l	$c1af4,d0
	beq.s	w2
	rts
w3:	bsr.s	vb
	move.l	$c1aec,d0
	beq.s	w3
	rts

vb:	move.w	INT1,d0			; video pending: later
	btst	#0,d0
	beq.s	.n
	move.w	#$101,INT1
	move.w	d0,INT2
	st	MISS
.n:	rts

; the ISR's start, after the new OLP. OBF: a late ISR (the display is on) left the object processor waiting for
; the GPU for good: only the background until the next race (JagMCP); written before the stop (after it: no
; effect). Then the GPU stopped at once, even in its OP interrupt (left to end it, the same freeze), and
; G_FLAGS (Burnout: G_FLAGS first). (road.s mdraw calls it; 2P: $8d1e)
gstop:	move.w	#0,OBF
	move.l	#0,G_CTRL
	move.l	#$4080,G_FLAGS		; the instruction it replaces
	rts

; Burnout's $9c9c: +$44(a0) += the curvatures (4th byte of the TRKB records) from distance d2 to d1,
; x 256 (the backdrop's turn), 2.5 x faster: the camera's flight to the grid sums most of the lap every
; frame (4.4 ms: frames missed in the start wipe)
curve:	movem.l	d1-d3/a1-a2,-(sp)
	move.l	d2,d3
	addq.l	#1,d2
	and.b	#$e0,d2
	addq.l	#1,d1
	and.b	#$e0,d1
	sub.l	d2,d1
	lsr.l	#5,d1			; records
	beq.s	.e
	lsr.l	#3,d3
	and.b	#$fc,d3
	add.l	#TRKB+3,d3
	movea.l	d3,a2
	suba.l	a1,a1
	move.w	d1,d3
	lsr.w	#3,d1
	and.w	#7,d3
	bra.s	.r1
.r:	move.b	(a2),d2
	ext.w	d2
	adda.w	d2,a1
	addq.l	#4,a2
.r1:	dbra	d3,.r
	bra.s	.g1
.g:	
	.rept	8
	move.b	(a2),d2
	ext.w	d2
	adda.w	d2,a1
	addq.l	#4,a2
	.endr
.g1:	dbra	d1,.g
	move.l	a1,d3
	lsl.l	#8,d3
	add.l	d3,$44(a0)
.e:	movem.l	(sp)+,d1-d3/a1-a2
	rts

; the end: the sound (music.s, ~3.5 ms) last, interruptible: the next frame's ISR goes first (its own
; sound waits, then runs right after: at most one owed, one time running: a second one is dropped, else
; the main program never ran again when the ISR and the sound fill the frame)
end:	addq.w	#1,OWED
	tst.b	MISS
	bne.s	.m
	tst.b	SBUSY
	bne.s	.ex
	st	SBUSY
	move.w	60(sp),d0
	move.w	d0,sr			; as interrupted
.lp:	movea.l	SNDP(pc),a0
	jsr	(a0)
	move.w	OWED,d0
	clr.w	OWED
	subq.w	#1,d0
	beq.s	.o
	tst.b	SBUSY			; $ff the first time, then 1
	bpl.s	.o
	move.b	#1,SBUSY
	move.w	#1,OWED
	bra.s	.lp
.o:	move.w	#$2700,sr
	sf	SBUSY
.ex:	movem.l	(sp)+,d0-d7/a0-a6
	rte
.m:	sf	MISS
	movem.l	(sp)+,d0-d7/a0-a6
	move.l	$100.w,-(sp)
	rts
	.even
