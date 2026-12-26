; 9 tracks instead of 8 (patches/20_tracks.py): stubs called from the race and title modules.
; Position-independent (stored in the cart): entry n = blob + 4n.
	.68000
	.org	0
	bra.w	rec_a0			; 0: d0 = track -> a0 = its record pair
	bra.w	wrap_2052		; 4: d0 = $2052 + d1, modulo 9 (title module track choice)

; Records: tracks 0-7 at $2000+4t (second table +$20), set to defaults by the game at boot.
; Track 8 at $2100 (RAM $2100-$2eff is unused and zero), set on first use to the defaults of
; Burnout track 5 (whose scenery it uses).
; shortcut: assumes nothing else clears or uses $2100-$2123; move it if a module does.
rec_a0:	cmp.w	#8,d0
	beq.s	.trk8
	lsl.w	#2,d0
	lea	$2000.w,a0
	adda.w	d0,a0
	rts
.trk8:	lea	$2100.w,a0
	tst.l	(a0)
	bne.s	.done
	move.l	#$11751ad0,(a0)
	move.l	#$11751ad0,$20(a0)
.done:	rts

wrap_2052:
	move.w	$2052.w,d0
	add.w	d1,d0
	bpl.s	.pos
	moveq	#8,d0
.pos:	cmp.w	#8,d0
	ble.s	.ok
	moveq	#0,d0
.ok:	rts
