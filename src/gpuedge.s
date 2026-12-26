; GPU race program (1 player), replaces $f03390-$f033cf (64 bytes): racers' lateral limit.
; Original: |x| (racer +$28) >= $10200 (grass) -> clamped at $16800, speed -= speed/32.
; New (the GB car never leaves the road, no slowdown): x + K*curvature is kept within +-EDGE.
; The car sprite shows shifted by about K*curvature in curves (outwards on one side, inwards on
; the other), so the window follows the curve. Curvature = track file byte 3 of the racer's entry.
	.68000
	.org	$f03390
	.gpu
	.org	$f03390
	load	(r14+9),r2		; position
	movei	#TRK+3,r3
	shrq	#5,r2
	shlq	#2,r2
	add	r3,r2
	loadb	(r2),r3
	shlq	#24,r3
	sharq	#24,r3			; signed curvature
	movei	#K,r4
	imult	r4,r3			; r3 = shift
	load	(r14+10),r1
	movei	#EDGE,r2
	add	r3,r1
	move	r2,r4
	neg	r4
	cmp	r2,r1
	jr	mi,.lo
	nop
	move	r2,r1
.lo:	cmp	r4,r1
	jr	pl,.st
	nop
	move	r4,r1
.st:	sub	r3,r1
	store	r1,(r14+10)
	nop				; falls through to $f033d0
