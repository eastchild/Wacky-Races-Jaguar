; DSP mixer fix (patches/60_music.py): at each pass's start (jump from $f1b128), voices 0-4 (the GB
; channels + the race's engine, src/music.s) whose pointer is off their sample [end - loop, end + loop) restart at its
; start. music.s sets the pointer when the sample changes, but the mixer writes each voice's pointer
; back at the end of its pass: a write during the pass was undone, and the voice played the bytes
; below / above its sample (other samples: a buzz) for up to tens of frames (DSP / VBlank phases).
; Lives in the skipped song sequencer ($f1b406-$f1b6ee, only reached from $f1b06c).
	.68000
	.org	$f1b406
	.dsp
	.org	$f1b406
	movei	#$f1bbb8,r14
	movei	#$80,r6
	moveq	#4,r5
.lp:	move	pc,r7			; (rmac -fr: no movei of a label)
	load	(r14+2),r2		; loop length (0: one-shot, left alone)
	load	(r14),r0		; pointer
	load	(r14+1),r1		; end
	cmpq	#0,r2
	jr	eq,.nx
	nop
	move	r1,r3
	sub	r2,r3			; start
	move	r0,r4
	sub	r3,r4			; pointer - start (unsigned)
	add	r2,r2
	cmp	r2,r4
	jr	cs,.nx			; below 2 x loop: on its sample
	nop
	store	r3,(r14)		; pointer = start
	moveq	#24,r4
	store	r4,(r14+4)		; from the long's first byte, fraction 0
.nx:	subq	#1,r5
	jump	pl,(r7)
	add	r6,r14			; (delay slot) next voice
	movei	#$f1bbb8,r14		; the replaced instructions ($f1b128)
	movei	#$80,r15
	movei	#$f1b134,r0
	jump	(r0)
	nop
