; GB ground and road (patches/20_tracks.py groundroad/roadtex/bridges). Replaces the race module's
; $fa2a (jmp here), run once at race start after the track files are loaded. Lives in the cart.
; TAB = cart table of 9 longs (one per track slot) -> blob: 256 words G (the grass's BG colour over
; one band period of 1024 position units), 256 words W (the same under the bridges), word NPAL,
; NPAL x 4 RGB words (the GB road palettes, tools/gbroadpal.py), word P, P x 38 bytes (the GB
; road texture: 2 px per byte = (index0 x 4 + index1) x 4, a long offset in the pair LUT), word PB, PB rows of 76 RGB words (the bridges' planks); written to road buffer rows:
; the tile in each palette (NPAL x P rows), then the planks ($6ef60, 88 16-bit px per row: px 0-5 / 82-87 = Burnout's shoulders
; -> 0, transparent: the ground colour shows; px 6-81 = the road). The track file uses only these.
; ZTAB = cart table of 36 longs (course = slot + 9 x set $2152, sets 0-3) -> word NH, then the bridges
; (first, end) in half entries, $ffff, then runs (first half entry, count, RGB) of the GB ground around
; the surfaces written over it, $ffff. GROUNDRAM gets the course's ground per half entry (16
; units; the GPU reads word (distance >> 4)): NH words, W's inside a bridge, G's elsewhere, colour
; = ramp[(4 i) & 255] (inside a bridge i counts from its start: the GB shot's planks / rails line
; up with the road tile's); and its last 1 KB (negative distances: the grid behind the line) G's.
; Speed (2026-12-06, the white screen after the course card): the ground's grass is one 64-word
; band period written by the 68000 and repeated by the BLITTER (overlapping forward copy, phrase
; mode) while the 68000 does the road; bridges and negative distances after it. The road: a LUT of
; 16 longs per palette (2 px per lookup). The blitter is idle here (Burnout's GPU stopped by the
; title module, $a448; the race uses it from the 68000 too, $8314).
	.68000
	.org	0
B_CMD	equ	$f02238
	movem.l	d0-d5/a0-a5,-(sp)
	bsr	ptrs
	lea	GROUNDRAM,a2
	move.w	(a3)+,d1		; NH
	moveq	#0,d5			; the grass: G[(4 i) & 255], i = 0-63
.g64:	move.w	(a1,d5.w),(a2)+
	addq.w	#8,d5
	cmp.w	#512,d5
	bne.s	.g64
.bw:	move.l	B_CMD,d0		; (68000: long accesses only to the blitter)
	btst	#0,d0
	beq.s	.bw
	move.l	#GROUNDRAM+128,$f02200	; A1_BASE: dest = the period's end
	move.l	#$3020,d0		; PITCH1 | PIXEL16 | WID64 | XADDPHR (y stays 0: x is linear)
	move.l	d0,$f02204		; A1_FLAGS
	move.l	d0,$f02228		; A2_FLAGS
	move.l	#GROUNDRAM,$f02224	; A2_BASE: source = the period, 16 phrases behind
	moveq	#0,d0
	move.l	d0,$f0220c		; A1_PIXEL
	move.l	d0,$f02230		; A2_PIXEL
	move.w	d1,d0
	sub.w	#64,d0
	bset	#16,d0			; 1 x (NH - 64) px
	move.l	d0,$f0223c		; B_COUNT
	move.l	#$01800001,B_CMD	; LFU_REPLACE | SRCEN
	lea	1024(a1),a1		; past G and W: the road's palettes, its tile, then the planks
	lea	$6ef60,a0
	moveq	#0,d2
	move.w	(a1)+,d5		; NPAL
	movea.l	a1,a2			; palettes: NPAL x 4 RGB words (colour index 0-3)
	move.w	d5,d0
	lsl.w	#3,d0
	adda.w	d0,a1
	move.w	(a1)+,d3		; P: the tile, P x 38 pair bytes
	subq.w	#1,d5
	lea	-64(sp),sp
	movea.l	sp,a5			; LUT: entry (i0 x 4 + i1) = C[i0] << 16 | C[i1]
.pal:	movea.l	a5,a4
	moveq	#0,d0
.lut:	move.w	d0,d1
	lsr.w	#1,d1
	and.w	#6,d1
	move.w	(a2,d1.w),(a4)+
	move.w	d0,d1
	add.w	d1,d1
	and.w	#6,d1
	move.w	(a2,d1.w),(a4)+
	addq.w	#1,d0
	cmp.w	#16,d0
	bne.s	.lut
	movea.l	a1,a3			; the tile in this palette
	move.w	d3,d4
	subq.w	#1,d4
	moveq	#0,d0
.trow:	move.l	d2,(a0)+
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	.rept	38
	move.b	(a3)+,d0
	move.l	(a5,d0.w),(a0)+
	.endr
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	dbra	d4,.trow
	addq.l	#8,a2
	dbra	d5,.pal
	lea	64(sp),sp
	move.w	d3,d0
	mulu	#38,d0
	adda.l	d0,a1
	move.w	(a1)+,d3		; PB: the planks, RGB rows
	subq.w	#1,d3
	bmi.s	.gnd			; no bridge on this course
.row:	move.l	d2,(a0)+
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	moveq	#75,d1
.px:	move.w	(a1)+,(a0)+
	dbra	d1,.px
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	move.l	d2,(a0)+
	dbra	d3,.row
.gnd:	move.l	B_CMD,d0		; the grass copied
	btst	#0,d0
	beq.s	.gnd
	bsr	ptrs
	addq.l	#2,a3			; past NH
	lea	512(a1),a4		; W
.br:	moveq	#0,d3
	move.w	(a3)+,d3		; a bridge's first half entry ($ffff: no more)
	cmp.w	#$ffff,d3
	beq.s	.run
	move.w	(a3)+,d4		; its end
	sub.w	d3,d4
	lea	GROUNDRAM,a2
	add.l	d3,d3
	adda.l	d3,a2
	moveq	#0,d5			; W from the bridge's start (the GB shot's planks / rails line up)
	bra.s	.bn
.bl:	move.w	(a4,d5.w),(a2)+
	addq.w	#8,d5
	and.w	#510,d5
.bn:	dbra	d4,.bl
	bra.s	.br
.run:	moveq	#0,d3			; the GB ground around the surfaces (20_tracks.py shore()):
	move.w	(a3)+,d3		; first half entry ($ffff: no more), count, RGB colour
	cmp.w	#$ffff,d3
	beq.s	.neg
	move.w	(a3)+,d4
	move.w	(a3)+,d0
	lea	GROUNDRAM,a2
	add.l	d3,d3
	adda.l	d3,a2
	bra.s	.rn
.rl:	move.w	d0,(a2)+
.rn:	dbra	d4,.rl
	bra.s	.run
.neg:	lea	GROUNDRAM+$1fc00,a2	; negative distances
	move.w	#511,d1
.nl:	move.w	d1,d5
	lsl.w	#3,d5
	and.w	#510,d5
	move.w	(a1,d5.w),(a2)+
	dbra	d1,.nl
	movem.l	(sp)+,d0-d5/a0-a5
	rts

; -> a1 = the slot's blob (G, W, ...), a3 = the course's (NH, bridges, $ffff)
ptrs:	move.w	$20bc.w,d0
	move.w	d0,d1
	move.w	$2152.w,d2		; course set
	mulu	#9,d2
	add.w	d2,d1
	lsl.w	#2,d0
	lsl.w	#2,d1
	lea	TAB,a1
	movea.l	(a1,d0.w),a1
	lea	ZTAB,a3
	movea.l	(a3,d1.w),a3
	rts
