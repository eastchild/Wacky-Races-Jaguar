; Race module hook for the GB cars (assembled at CODE, in the old bike graphics area).
	.68000
	.org CODE
; carpal: replaces `lea $bae72,a0` at the head of the CLUT upload $10612 (which reloads a1 and
; d0-d5 right after), run at race start and again later, so it rebuilds everything from the
; build-time tables. The player (racer 0) drives GB car p = $214e (0-7, set by the menus); the
; racer that had car p gets car 0. For racer k, car c: 3 GB colours COLS+6c -> CLUT entries 1-3
; of block $be14[k] of the palette image $bae70 (entry n at +2n; racer 7, not in Burnout's 7-word
; $be14: entries 5-7 of block 0, its descriptors' OP INDEX +2: 90_racers.py); pose lists LISTS[c]
; (A, then B at +56) -> the GPU group tables GROUPS+4k (+64 A, +32 B); sequence copy SEQB[c] ->
; BASES[k]; the GB crash sequence XSC[c] / its timer XLC[c] -> XSEQS[k] / XLENS[k] (xcrash), the
; GB hit sequence HSC[c] -> HSEQS[k] (hcrash), the CLUT address and colours of the racer -> XCL[k]
; (xclut), the player's W shield colours WPC[c] -> XW, its lists LISTS[c] / BLISTS[c] -> PLV (pbpose).
	bra.w	carpal
	bra.w	xclut			; CODE + 4: road.s, every race frame
	bra.w	hcrash			; CODE + 8: road.s zap
	bra.w	pbpose			; CODE + 12: road.s bump, every race frame
carpal:	movem.l	d6/a2,-(a7)
	lea	XON,a0			; xclut: no explosion colours shown
	clr.l	(a0)+
	clr.l	(a0)
	move.w	$214e.w,d3
	cmp.w	#NC-1,d3
	bls.s	.pk
	moveq	#0,d3			; not a car (attract mode?): no swap
.pk:	add.w	d3,d3			; p*2
	moveq	#0,d2			; k*2
.rc:	move.w	d2,d4			; d4 = c*2
	beq.s	.k0
	cmp.w	d3,d4
	bne.s	.c
	moveq	#0,d4
	bra.s	.c
.k0:	move.w	d3,d4
.c:	lea	$bae7a,a0
	cmp.w	#14,d2
	beq.s	.k7
	lea	$be14,a0
	move.w	(a0,d2.w),d1
	lsl.w	#5,d1
	lea	$bae72,a0
	adda.w	d1,a0
.k7:	move.w	d4,d1
	add.w	d4,d1
	add.w	d4,d1
	lea	COLS,a1
	adda.w	d1,a1
	move.w	d2,d5
	lsl.w	#2,d5			; k*8
	lea	XCL,a2
	move.l	a0,d6
	add.l	#$f00400-$bae70,d6	; palette image -> CLUT
	move.l	d6,(a2,d5.w)
	move.l	a1,4(a2,d5.w)
	move.w	(a1)+,(a0)+
	move.w	(a1)+,(a0)+
	move.w	(a1)+,(a0)+
	move.w	d4,d1
	add.w	d1,d1			; c*4
	move.w	d2,d0
	add.w	d0,d0			; k*4
	lea	LISTS,a1
	move.l	(a1,d1.w),d5
	lea	GROUPS,a0
	move.l	d5,(a0,d0.w)		; group 2 (unused)
	move.l	d5,64(a0,d0.w)		; group 0: list A (wheel frame a)
	add.l	#56,d5
	move.l	d5,32(a0,d0.w)		; group 1: list B (wheel frame b, gpupose.s)
	lea	SEQB,a1
	lea	BASES,a0
	move.l	(a1,d1.w),(a0,d0.w)
	lea	XSC,a1
	lea	XSEQS,a0
	move.l	(a1,d1.w),(a0,d0.w)
	lea	XLC,a1
	lea	XLENS,a0
	move.w	(a1,d4.w),(a0,d2.w)
	lea	HSC,a1
	lea	HSEQS,a0
	move.l	(a1,d1.w),(a0,d0.w)
	tst.w	d2
	bne.s	.nw
	lea	WPC,a1
	move.l	(a1,d1.w),XW
	lea	LISTS,a1
	move.l	(a1,d1.w),PLV		; pbpose: the player's list A and tilted lists
	lea	BLISTS,a1
	move.l	(a1,d1.w),PLV+4
.nw:
	addq.w	#2,d2
	cmp.w	#2*N,d2
	bne	.rc
; fixed-racer sequence starts (move.l #seq,$6ba3c/$6bae0): immediate = BASES[racer] + offset
; (rmac evaluates left to right: 4*FK+BASES, not BASES+4*FK)
	move.l	4*FK0+BASES,d0
	add.l	#FO0,d0
	move.l	d0,FA0
	move.l	4*FK1+BASES,d0
	add.l	#FO1,d0
	move.l	d0,FA1
	move.l	4*FK2+BASES,d0
	add.l	#FO2,d0
	move.l	d0,FA2
	move.l	4*FK3+BASES,d0
	add.l	#FO3,d0
	move.l	d0,FA3
	movem.l	(a7)+,d6/a2
	lea	$bae72,a0
	rts

; xcrash (Burnout's crash $d4b6, via its sequence stub): a0 = racer -> +$30 = its car's GB crash
; sequence (explosion, wreck, hidden: 8 frames a step), +$6e = its timer (GB: C1FF steps, then $80)
xcrash:	sub.l	#RBASE,d0
	divu	#$a4,d0
	and.l	#7,d0
	move.l	a1,-(a7)
	lea	XLENS,a1
	add.w	d0,d0
	move.w	(a1,d0.w),$6e(a0)
	lea	XSEQS,a1
	add.w	d0,d0
	move.l	(a1,d0.w),$30(a0)
	move.l	(a7)+,a1
	rts

; hcrash (road.s zap, after $d4b6): a0 = racer -> +$30 = its car's GB hit sequence (cloud, wreck: 8
; frames a step), +$6e = its timer
hcrash:	move.l	d0,-(a7)
	move.l	a0,d0
	sub.l	#RBASE,d0
	divu	#$a4,d0
	and.l	#7,d0
	lsl.w	#2,d0
	move.l	a1,-(a7)
	lea	HSEQS,a1
	move.l	(a1,d0.w),$30(a0)
	move.w	#HLEN,$6e(a0)
	move.l	(a7)+,a1
	move.l	(a7)+,d0
	rts

; xclut (every race frame): a racer in the explosion steps of its GB crash sequence (step = +$68 /
; 16 < XST) shows the explosion's 3 colours XCOL in its CLUT entries 1-3, in the cloud steps of its
; hit sequence (< HST) the cloud's CCOL; the player (d0 = 0-15, -1 none: road.s) the W shield's
; colours XW + 6 d0; its car's back once after (only then: Burnout's own CLUT writes are left alone)
xclut:	movem.l	d0-d3/a0-a5,-(a7)
	move.w	d0,d3
	lea	RBASE,a0
	lea	XSEQS,a1
	lea	XCL,a2
	lea	XON,a4
	moveq	#N-1,d2
.one:	tst.w	$6e(a0)
	beq.s	.wsh
	move.l	$30(a0),d0
	lea	XCOL,a3
	moveq	#XST,d1
	cmp.l	(a1),d0
	beq.s	.st
	lea	CCOL,a3
	moveq	#HST,d1
	cmp.l	HSEQS-XSEQS(a1),d0
	bne.s	.wsh
.st:	lsl.w	#4,d1
	cmp.w	$68(a0),d1
	bhi.s	.on			; step < its colour steps
.wsh:	tst.w	d3
	bmi.s	.car
	movea.l	XW,a3
	mulu	#6,d3
	adda.w	d3,a3
.on:	st	(a4)
	bra.s	.put
.car:	tst.b	(a4)
	beq.s	.nx
	clr.b	(a4)
	movea.l	4(a2),a3
.put:	movea.l	(a2),a5
	move.w	(a3)+,(a5)+
	move.w	(a3)+,(a5)+
	move.w	(a3)+,(a5)
.nx:	moveq	#-1,d3			; (the W: racer 0 only)
	lea	$a4(a0),a0
	addq.l	#4,a1
	addq.l	#8,a2
	addq.l	#1,a4
	dbra	d2,.one
	movem.l	(a7)+,d0-d3/a0-a5
	rts

; pbpose (road.s bump, every race frame): d0.w = 0 the player's car (racer 0) normal (lists A / B),
; 1 / -1 tilted, bouncing off a rival (GB 01:62f6 steps 1-6: PLV+4 = its list for PB 1 (GB C526 $81),
; + 56 for PB -1 ($01)) -> its GPU groups 0 and 1
pbpose:	movem.l	d1-d2/a0,-(a7)
	move.l	PLV,d1
	moveq	#56,d2
	add.l	d1,d2
	tst.w	d0
	beq.s	.set
	move.l	PLV+4,d1
	tst.w	d0
	bpl.s	.one
	add.l	#56,d1
.one:	move.l	d1,d2
.set:	lea	GROUPS,a0
	move.l	d1,64(a0)
	move.l	d2,32(a0)
	movem.l	(a7)+,d1-d2/a0
	rts

; seqbase: d0 = racer struct address -> d0 = that racer's copy of the animation sequences
; (BASES, set by carpal). Racer structs: RBASE + k * $a4 (90_racers.py; Burnout's $6ba0c).
seqbase: sub.l	#RBASE,d0
	divu	#$a4,d0
	cmp.w	#7,d0
	bls.s	.ok
	moveq	#0,d0
.ok:	and.l	#7,d0
	lsl.w	#2,d0
	move.l	a2,-(a7)
	lea	BASES,a2
	move.l	(a2,d0.w),d0
	move.l	(a7)+,a2
	rts
