; GPU race program (1 player), replaces $f03486-$f034a5 (32 bytes): pose group selection.
; Original: r18 = $19eac (3 group pointers, shared by all bikes) + 4*group, group chosen from
; |hi - lo| of racer word pair (r14+24) (the bike's suspension). New: the group pointers are per
; racer, in 3 tables of 8 longs placed right below the (relocated) sprite descriptor table that r13
; walks (r13 = table + 4*racer): r18 = r13 - 32 - 32*group. Group = bit 8 of the racer's position
; (r14+9): the GB car's two wheel frames (10_cars.py lists A / B) alternate every 256 position
; units, ~4.5 frames at full speed as on the GB (4-5 frames each), still when the car stops.
	.68000
	.org	$f03486
	.gpu
	.org	$f03486
	load	(r14+9),r20		; position
	move	r13,r18
	shrq	#8,r20
	subq	#32,r18
	shlq	#31,r20
	shrq	#26,r20			; 32 * bit 8
	sub	r20,r18
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop
	nop				; falls through to $f034a6: load (r18),r18
