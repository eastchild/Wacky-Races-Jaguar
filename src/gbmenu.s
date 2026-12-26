; GB menus on the Jaguar (patches/30_menu.py). Lives in the cart, entered by a jmp from the title
; module's menu loop ($846e: everything is initialised, its VBlank ISR is $90ba). Our VBlank ISR
; rebuilds our OP list: slot 0 = the screen (160x144 8 bpp, x2 / x1.5, palette -> CLUT when a new
; screen is shown), on the title the road (one 16 bpp scaled bitmap per Jaguar line, Burnout style:
; ROADTAB per line, texture row = (entry base + scroll) mod P) and the sprite overlay (8 bpp, 0 =
; transparent; its animated colours rewritten every frame), then STOP. Screens are packed (trap #1
; unpacks). Flow (v1): title (ARCADE..OPTIONS, Up/Down) -> racer (Left/Right) -> challenge ->
; course card -> leaves through the title module's start-race path ($a3a4) with $2052 = track
; slot, $204e = car, $204c = mode (0). Option = back.
; Symbols from 30_menu.py (also PODBG PODCH PODFONT PODMSG PODXY BOXW PLANGS UNLK): SCREENS OVLS ROWSDATA ROADTAB NJ PMOD SPEED FIRST CHSLOTS CARDS P1LOW P2HI P2HIT ENDSLOTS CHAMPSLOTS PNAMES
; P2LO P3LO GTAB GIDX NG GLOOP BOOTS NBOOT T_INTRO IIMG IMGTAB IREC NIF T_LANG SREC SIGN1 OVB TTDIG
; TTD0 TTREC0 T_FALL FSIGN FCAR YP_FALL NFALL NFCAR FSIGNS FALLTAB FCARS.
	.68000
	.include	"ram.inc"
	.org	0
FB0	equ	$130670			; screen buffers: 512 bytes palette + 160x144 pixels (title graphics area)
FB1	equ	$136270
OVL	equ	$13c000			; title overlay: 160x144 pixels, word n, n x (index, 32 colours)
ROWS	equ	$142800			; road texture rows (88 16 bpp px)
LIST	equ	$144000			; OP lists (2, alternating: the OP modifies the shown one), 32-byte slots
LIST1	equ	LIST+$1000		; (+$1000: road links (precomputed for LIST) only change by 2 in phrase 1 high)
VARS	equ	$146000
SCORES	equ	$2170			; CHAMPIONSHIP: points per GB id (8 words)
CUPS	equ	$215c			; ARCADE cups: bit 0 FUN, 1 SUPER won, 2 CRAZY unlocked
TTREC	equ	$2180			; TIME TRIAL records per course (9 words, GB seconds; TTREC0 at boot)
PEND	equ	VARS			; buffer to show at the next VBlank (0 = none)
CURPIX	equ	VARS+4
FRONT	equ	VARS+8
BACK	equ	VARS+12
FRAMES	equ	VARS+16
PADOLD	equ	VARS+20
SEL	equ	VARS+22			; title cursor 0-4
RACER	equ	VARS+24			; GB racer 0-7
CHAL	equ	VARS+26			; 0-2
SLOT	equ	VARS+28
ROADON	equ	VARS+30
OVLON	equ	VARS+32
SCROLL	equ	VARS+34
SAVEISR	equ	VARS+36
READY	equ	VARS+40			; list built for the next VBlank
LPAL0	equ	VARS+44			; palette to load when LIST / LIST1 gets shown (0 = none)
LPAL1	equ	VARS+48
GFR	equ	VARS+52			; ground colour cycle frame (0..GLOOP-1)
CLIPON	equ	VARS+54			; boot logo playing: CLUT[1..CLIPN] = palette of frame CF
CF	equ	VARS+56
CLIPF	equ	VARS+58			; its frames
CLIPN	equ	VARS+60
CLIPPAL	equ	VARS+62
INTRO	equ	VARS+66			; GB intro playing (cleared by the ISR at its end)
IFR	equ	VARS+68			; its frame
IPTR	equ	VARS+70			; its next frame record (cart)
LANG	equ	VARS+74			; language 0-5 (screen ids: + 10 * LANG for racers and challenges)
MODE	equ	VARS+76			; title choice 0-3 (ARCADE ENDURANCE CHAMPIONSHIP TIME TRIAL)
TTC	equ	VARS+78			; TIME TRIAL course 0-8
OC	equ	VARS+80			; OPTIONS cursor row 0-3
DIFV	equ	VARS+82			; OPTIONS difficulty (GB order: 0 PRO 1 KAMIKAZE 2 BABY)
SPDU	equ	VARS+84			; OPTIONS speed unit (0 KMH 1 MPH)
OBJON	equ	VARS+86			; static object list OBJREC shown (TIME TRIAL header, OPTIONS)
OBJREC	equ	VARS+$100		; word n, n x (image, rows skipped, rows, XPOS, YPOS) (13 in OPTIONS:
					; its last 4 bytes over BROWS, used by the intro only)
SPTR	equ	VARS+88			; intro sprite records (cart): next frame to compose
PWE	equ	VARS+92			; OPTIONS PASSWORD being typed (GB CAA0)
PWC	equ	VARS+94			; its cursor 0-6 (GB CAA1)
PWB	equ	VARS+96			; its 7 letters 0-25 (GB CAA2-CAA8; kept until power off)
BROWS	equ	VARS+$180		; per sprite layer (3): used box y0 y1 x0 x1 (8 bytes)
PSIGN	equ	VARS+108		; intro: published frame's sign records
NEWBUF	equ	VARS+112		; intro: published sprite layer (0-2)
BUILT	equ	VARS+114		; layer of the list built for the next VBlank
SHOWN	equ	VARS+116		; layer of the list on screen
TAKEN	equ	VARS+118		; the ISR has built a list with the published frame
RSON	equ	VARS+120		; racer select objects shown (RAWPUB)
FRC	equ	VARS+122		; racer select frame
TRT	equ	VARS+124		; transition frame (-1 = none)
TRD	equ	VARS+126		; transition direction (+1 Right, -1 Left)
NEWR	equ	VARS+128		; transition: the next racer
TOFF	equ	VARS+130		; text strip offset
RAWPUB	equ	VARS+132		; published object list (RAWB0 / RAWB1)
TPERV	equ	VARS+136		; current text: period, strip width
TWV	equ	VARS+138
RAWB0	equ	VARS+$200		; word n, n x (data.l, data width, shown width (phrases), rows, XPOS, YPOS, trans)
RAWB1	equ	VARS+$280
RSENT	equ	10			; = 30_menu.py: RSIMG entries per racer
PPTS	equ	VARS+168		; CHAMPIONSHIP podium: the player's points in this race,
PPOS	equ	VARS+170		; place in the championship,
PTOT	equ	VARS+172		; total points
SUBRET	equ	VARS+174		; .l ptext: the message's next byte while a substitution is typed
STAND	equ	VARS+180		; 8 bytes: GB ids by championship points
SUBBUF	equ	VARS+188		; 32 bytes: the substitution typed
CUPK	equ	VARS+220		; ARCADE: the podium's 2nd message (cupmsg) -> the PASSWORD screen
EFR	equ	VARS+222		; ending scenes (efr): frame
ESC	equ	VARS+224		; .l scenery columns (2 words a frame)
EDSC	equ	VARS+228		; .l scenery bands: 2 x (RAM, width, rows, YPOS)
ETX	equ	VARS+232		; .l text strip (RAM; 0 = none)
ESQ	equ	VARS+236		; .l sprite records (image, XPOS, YPOS a frame; image -1 = none)
EIM	equ	VARS+240		; .l sprite images (RAM, width, height)
ETW	equ	VARS+244		; text strip width
ELEN	equ	VARS+246		; ending: frames
ETF	equ	VARS+248		; text: its first frame moving
SKIND	equ	VARS+144		; sign select: 0 challenge (CHAL), 1 TIME TRIAL course (TTC)
SCUR	equ	VARS+146		; the sign shown (SIGNS index)
SSLD	equ	VARS+148		; challenge slide show: picture
STIM	equ	VARS+150		; its frames left (0 = no slide show)
STRF	equ	VARS+152		; transition frame (-1 = none)
SNEW	equ	VARS+154		; transition: the new sign
SPA	equ	VARS+156		; RAM of the sign shown / of the next one
SPB	equ	VARS+160
SPAR	equ	VARS+164		; crop buffer (0-2)
FADEPAL	equ	VARS+$300		; card fade: the card's palette (512 bytes)
SIGN0	equ	$13c000			; intro images (= 30_menu.py): signs, 8x16 sprite tiles
; SIGN1 (right after SIGN0, by its size) and OVB (2 sprite layers, $6000 apart) from 30_menu.py
SIGN2	equ	$130670			; (screen buffer FB0, free during the intro)
SPRS	equ	$147000
FXMOVE	equ	$100+20			; GB bank $21 effects (MSFXQ, every bank 0 call of 21:4015): cursor /
FXSET	equ	$100+21			; letter; OPTIONS value, PASSWORD, wrong password; the sign falls (GB
FXFALL	equ	$100+22			; 01:6fd9), lands (01:6fe9)
FXLAND	equ	$100+12

gbmenu:	move.l	$100.w,SAVEISR
	move.l	#FB0,FRONT
	move.l	#FB1,BACK
	move.l	#FB0+512,CURPIX
	clr.l	PEND
	clr.l	FRAMES
	move.w	#$ff,PADOLD		; buttons held when entering are not new presses
	clr.w	SEL
	clr.w	RACER
	clr.w	CHAL
	clr.w	ROADON
	clr.w	OVLON
	clr.w	SCROLL
	clr.l	LPAL0
	clr.l	LPAL1
	move.l	#4,LIST+4		; both lists = STOP until built
	clr.l	LIST
	move.l	#4,LIST1+4
	clr.l	LIST1
	move.l	#LIST,READY
	clr.w	CLIPON
	clr.w	INTRO
	clr.w	LANG
	clr.w	MODE
	clr.w	TTC
	clr.w	DIFV
	clr.w	SPDU
	clr.w	OBJON
	clr.w	RSON
	move.l	#RAWB0,RAWPUB
	clr.w	RAWB0
	lea	isr(pc),a0
	move.l	a0,$100.w
	cmp.w	#$5742,$2140.w		; menus seen once (boot logos, intro, language): back from a race
	bne	boot
	move.w	$2142.w,LANG
	move.w	$2144.w,SPDU
	move.w	$204a.w,d0
	lea	DIFINV(pc),a0
	move.b	(a0,d0.w),d0
	ext.w	d0
	move.w	d0,DIFV
	move.w	$2146.w,d0		; ARCADE: courses of the challenge raced so far (0 = none)
	bne.s	.arc
	tst.w	$214a.w			; ENDURANCE: courses won + the one raced (0 = none)
	bne	endur
	tst.w	$214c.w			; CHAMPIONSHIP: courses raced (0 = none)
	bne	champ
	tst.w	$2152.w			; TIME TRIAL: course set 0 (gbmenu go)
	beq	ttend
	bra	title
.arc:	move.w	$214e.w,RACER
	move.w	$2148.w,d1
	move.w	d1,CHAL
	tst.w	RESULT.w			; quit by the pause menu (RESULT 0): no podium (TOP3 / RPOS are
	bne.s	.res			; another race's), the title, as CHAMPIONSHIP / TIME TRIAL
	clr.w	$2146.w
	bra	title
.res:	move.w	RESULT.w,d2		; GB rule: places 1-3 qualify (road.s RESULT; $ff = TIME out)
	subq.w	#1,d2
	cmp.w	#3,d2
	bcs.s	.qq
	subq.w	#1,d0			; not qualified: podium "Try again?" (TIME OVER: the GB's sign), A =
	move.w	d0,$2146.w		; this course again, B = quit
	bsr.s	.slot
	cmp.w	#$ff,RESULT.w
	bne.s	.pod
	bsr	tover
	bra.s	.ans
.pod:	moveq	#5,d7
	bsr	podium
.ans:	btst	#4,d0
	bne	go
	clr.w	$2146.w
	bra	title
.qq:	bsr	cupmsg			; podium: next challenge / a cup won (+ CRAZY, + a racer unlocked)
	move.w	d7,CUPK
	bsr	podium
	bsr	pwshow			; then the GB's PASSWORD screen (the CRAZY CUP announced, a racer unlocked)
	move.w	$2146.w,d0
	move.w	CHAL,d1
	cmp.w	#3,d0
	bhs.s	.cdone
	bsr.s	.slot			; next course of the challenge: its card, then the race
	bra	card
.cdone:	clr.w	$2146.w			; challenge over
	cmp.w	#2,CHAL
	beq	ending			; CRAZY won: the GB's ending, credits, THE END, then the title
	clr.w	CHAL			; else the challenge select on FUN (GB scene 6: 06:403c clears its
	clr.w	MODE			; cursor CAE9)
	bra	chal
.slot:	mulu	#3,d1			; SLOT = CHSLOTS[CHAL][d0]
	add.w	d1,d0
	add.w	d0,d0
	lea	CHSLOTS,a0
	move.w	(a0,d0.w),SLOT
	rts

; GB boot logos (Infogrames, Warner): BOOTS = NBOOT x (packed image, palette table, frames, n),
; played at the GB's pace (one palette per frame); a button skips to the title
boot:	lea	BOOTS,a2
	moveq	#NBOOT-1,d6
.cl:	move.l	(a2)+,d1
	move.l	#OVL,d2
	bsr	unpack
	move.l	(a2)+,CLIPPAL
	move.w	(a2)+,CLIPF
	move.w	(a2)+,CLIPN
	clr.w	CF
	move.l	#OVL,CURPIX
	move.w	#1,CLIPON
.bw:	bsr	waitpad
	and.w	#$f0,d0
	bne.s	.sk
	move.w	CF,d0
	cmp.w	CLIPF,d0
	blo.s	.bw
	clr.w	CLIPON
	dbra	d6,.cl
	bra.s	intro
.sk:	clr.w	CLIPON
	bra	lang

; GB intro credits: sky screen + per frame the sign and sprite objects (IREC, built by the ISR)
intro:	move.w	#4,MSONG.w		; the tunes: GB bank $21 songs (tools/gbmusic.py MENU, src/music.s)
	move.w	#T_INTRO,d0
	bsr	show
	lea	IIMG,a2
	move.l	(a2)+,d1
	move.l	#SIGN0,d2
	bsr	unpack
	move.l	(a2)+,d1
	move.l	#SIGN1,d2
	bsr	unpack
	move.l	(a2)+,d1
	move.l	#SIGN2,d2
	bsr	unpack
	move.l	(a2)+,d1
	move.l	#SPRS,d2
	bsr	unpack
	move.l	#IREC,IPTR		; next frame's sign records
	move.l	#SREC,SPTR		; next frame's sprite records
	move.l	#IREC,PSIGN		; published frame (sign records, sprite layer NEWBUF)
	lea	OVB,a0			; the 3 sprite layers transparent
	move.w	#3*$6000/4-1,d0
.oz:	clr.l	(a0)+
	dbra	d0,.oz
	lea	BROWS,a0		; empty boxes
	moveq	#2,d0
.ob:	move.l	#$900000,(a0)+
	move.l	#$a00000,(a0)+
	dbra	d0,.ob
	clr.w	NEWBUF
	clr.w	BUILT
	clr.w	SHOWN
	clr.w	IFR
	move.w	#1,INTRO
; the main loop drives the intro: compose frame IFR's sprites into a free layer (neither shown nor
; in the next list), then publish it with the frame's sign records at once; the ISR shows the last
; published frame (late: the animation slows down, it never mixes frames)
.fr:	moveq	#0,d0
.pk:	cmp.w	SHOWN,d0
	beq.s	.pn
	cmp.w	BUILT,d0
	bne.s	.pg
.pn:	addq.w	#1,d0
	bra.s	.pk
.pg:	bsr	compose
	movea.l	IPTR,a0
	move.l	a0,d1
	move.w	(a0)+,d2
	mulu	#10,d2
	adda.l	d2,a0
	move.l	a0,IPTR
	move.w	sr,-(sp)
	ori.w	#$0700,sr
	move.l	d1,PSIGN
	move.w	d0,NEWBUF
	clr.w	TAKEN
	move.w	(sp)+,sr
.iw:	bsr	waitpad
	and.w	#$f0,d0
	bne.s	.isk
	tst.w	TAKEN
	beq.s	.iw
	addq.w	#1,IFR
	cmp.w	#909,IFR		; GB: song 1 from frame 712+917 (the sign arrives; IFR 0 = 712+8)
	bne.s	.i1
	move.w	#1,MSONG.w
.i1:	cmp.w	#986,IFR		; GB: the sign falls 77 frames after, lands 134 after
	bne.s	.i2
	move.w	#FXFALL,MSFXQ
.i2:	cmp.w	#1043,IFR
	bne.s	.i3
	move.w	#FXLAND,MSFXQ
.i3:	cmp.w	#NIF,IFR
	blo	.fr
.isk:	clr.w	INTRO

; GB language sign: Up/Down (wraps), A B C = this language
lang:	move.w	#1,MSONG.w
	move.w	LANG,d0
	add.w	#T_LANG,d0
	bsr	show
.ll:	bsr	waitpad
	btst	#0,d0
	beq.s	.lu
	move.w	#FXMOVE,MSFXQ
	subq.w	#1,LANG
	bpl.s	lang
	move.w	#5,LANG
	bra.s	lang
.lu:	btst	#1,d0
	beq.s	.ld
	move.w	#FXMOVE,MSFXQ
	addq.w	#1,LANG
	cmp.w	#6,LANG
	bne.s	lang
	clr.w	LANG
	bra.s	lang
.ld:	and.w	#$70,d0
	beq.s	.ll
	move.w	LANG,$2142.w		; kept for the next menus (after a race the module restarts)
	move.w	#$5742,$2140.w
	move.w	#UNLOCK0,$2150.w	; racers unlocked (bit = GB racer): the GB's start set
	clr.w	CUPS			; no cup won, CRAZY locked
	clr.l	PWB			; the password AAAAAAA
	clr.l	PWB+4
	clr.w	$2146.w			; no ARCADE challenge in progress
	clr.w	$214a.w			; no ENDURANCE in progress
	clr.w	$214c.w			; no CHAMPIONSHIP in progress
	lea	TTREC0,a0		; the GB's TIME TRIAL records
	lea	TTREC,a1
	moveq	#8,d0
.tr:	move.w	(a0)+,(a1)+
	dbra	d0,.tr
	move.w	SPDU,$2144.w		; speed unit (race HUD), set by OPTIONS

title:	clr.w	MSONG.w
	moveq	#0,d0
	bsr	show
	move.l	#ROWSDATA,d1
	move.l	#ROWS,d2
	bsr	unpack
	move.w	#1,ROADON
.ovl:	clr.w	OVLON
	move.w	SEL,d0
	lsl.w	#2,d0
	lea	OVLS,a0
	move.l	(a0,d0.w),d1
	move.l	#OVL,d2
	bsr	unpack
	move.w	#1,OVLON
.lp:	bsr	waitpad
	btst	#0,d0			; Up
	beq.s	.nu
	move.w	#FXMOVE,MSFXQ
	subq.w	#1,SEL
	bpl.s	.ovl
	move.w	#4,SEL
	bra.s	.ovl
.nu:	btst	#1,d0			; Down
	beq.s	.nd
	move.w	#FXMOVE,MSFXQ
	addq.w	#1,SEL
	cmp.w	#5,SEL
	bne.s	.ovl
	clr.w	SEL
	bra.s	.ovl
.nd:	and.w	#$70,d0			; A B C
	beq.s	.lp
	clr.w	OVLON
	clr.w	ROADON
	move.w	SEL,MODE		; 0 ARCADE 1 ENDURANCE 2 CHAMPIONSHIP 3 TIME TRIAL
	cmp.w	#4,SEL
	beq	options

; RACER SELECT (animated as the GB: tools/gbmenus.py racer_scene): background per language + objects
; built every frame by rsframe: scenery and road scrolling right (0.5 and 1 px/frame), the racer's
; text scrolling left (1 px/frame), the portrait, the car (its images, 48-frame cycle). Left/Right:
; 66-frame transition (cars and portraits slide 4 px/frame; the new text at its end).
racer:	move.w	#2,MSONG.w
	move.w	LANG,d0
	add.w	#T_RS,d0
	bsr	show
	move.l	#RSSTRIPS,d1
	move.l	#RSB,d2
	bsr	unpack
	move.w	RACER,d0
	bsr	rsload
	bsr	rstext
	clr.w	FRC
	move.w	#-1,TRT
	move.w	#1,RSON
.lp:	bsr	rsframe
	bsr	waitpad
	tst.w	TRT
	bpl.s	.adv			; transition: no input
	btst	#2,d0			; Left
	beq.s	.nl
	move.w	#-1,TRD
	move.w	RACER,d1
	subq.w	#1,d1
	bpl.s	.go
	moveq	#7,d1
	bra.s	.go
.nl:	btst	#3,d0			; Right
	beq.s	.nr
	move.w	#1,TRD
	move.w	RACER,d1
	addq.w	#1,d1
	cmp.w	#8,d1
	bne.s	.go
	moveq	#0,d1
.go:	move.w	#FXMOVE,MSFXQ
	move.w	d1,NEWR
	move.w	d1,d0
	bsr	rsload			; its images (the other slot)
	clr.w	TRT
	bra.s	.adv
.nr:	btst	#7,d0			; Option: back
	beq.s	.nb
	clr.w	RSON
	bra	title
.nb:	and.w	#$70,d0
	bne.s	.ok
.adv:	addq.w	#1,FRC
	move.w	TOFF,d0
	addq.w	#1,d0
	cmp.w	TPERV,d0
	blo.s	.t1
	moveq	#0,d0
.t1:	move.w	d0,TOFF
	tst.w	TRT
	bmi	.lp
	addq.w	#1,TRT
	cmp.w	#66,TRT
	blo	.lp
	move.w	NEWR,RACER		; transition over: the new racer and its text
	move.w	#-1,TRT
	bsr	rstext
	bra	.lp
.ok:	move.w	RACER,d1
	btst	d1,$2151.w		; locked: A does nothing (GB)
	beq	.adv
	clr.w	RSON
	move.w	MODE,d0
	beq	chal			; ARCADE: challenge
	cmp.w	#3,d0
	beq	ttsel			; TIME TRIAL: course
	add.w	d0,d0			; ENDURANCE / CHAMPIONSHIP: the 1st course (MODESLOT)
	lea	MODESLOT,a0
	move.w	(a0,d0.w),SLOT		; ENDURANCE / CHAMPIONSHIP: its 1st course (= ENDSLOTS[0] / CHAMPSLOTS[0])
	clr.w	$214a.w
	clr.w	$214c.w
	lea	SCORES,a0
	moveq	#3,d0
.sc:	clr.l	(a0)+
	dbra	d0,.sc
	bra	card

; back from a CHAMPIONSHIP race (GB: 9 courses in a row, scenes $24 + 3j, whatever the place; points
; by place CHPTS (GB scores at CB23 + 2 x GB id), after each race the podium: the place's message,
; "You earned N points" / "no points", then the place and total and the 8 racers' scores, after the
; 9th the final place and total) -> the next course's card and race; after the 9th the title (as
; the GB). Quit (pause, RESULT 0): the title.
champ:	move.w	$214e.w,RACER
	move.w	#2,MODE
	tst.w	RESULT.w
	beq	.quit
	lea	TOP3,a0			; points by place (the racers' order at the player's line)
	lea	CHPTS(pc),a2
	lea	SCORES,a3
	moveq	#7,d1
.pt:	moveq	#0,d0
	move.b	(a0)+,d0
	add.w	d0,d0
	move.w	(a2)+,d2
	add.w	d2,(a3,d0.w)
	dbra	d1,.pt
	bsr	gbpid
	lea	TOP3,a0			; PPTS = the player's points in this race
	moveq	#0,d1
.f:	cmp.b	(a0,d1.w),d0
	beq.s	.fd
	addq.w	#1,d1
	cmp.w	#8,d1
	bcs.s	.f
.fd:	add.w	d1,d1
	lea	CHPTS(pc),a2
	move.w	(a2,d1.w),PPTS
	bsr	stand
	bsr	podbg
	bsr	pplace
	moveq	#15,d0			; PODMSG 15 "You earned N points", 16 "no points"
	tst.w	PPTS
	bne.s	.k
	moveq	#16,d0
.k:	bsr	ptext
	moveq	#17,d0			; the place, the total, the 8 scores
	bsr	ptext
	cmp.w	#9,$214c.w
	bcs.s	.nx
	moveq	#18,d0			; the championship's final place and total
	bsr	ptext
	bsr	podwt
	clr.w	$214c.w
	cmp.w	#1,PPOS			; first of the standings: the ending, else the title (GB 0:057e)
	beq	ending
.quit:	clr.w	$214c.w
	bra	title
.nx:	bsr	podwt
	move.w	$214c.w,d0		; SLOT = CHAMPSLOTS[courses raced]
	add.w	d0,d0
	lea	CHAMPSLOTS,a0
	move.w	(a0,d0.w),SLOT
	bra	card

; back from a TIME TRIAL race (GB 2:739c): the player alone on the podium, "You have finished the
; race in MM'SS ..." (PODMSG 19: the time, the Turbo bonuses in the race (TTW) and picked up), a
; better time than the course's record (not an equal one) -> the new record and "you did the best
; time!" (20); a button -> the course select again. Quit (pause, RESULT 0): the title.
ttend:	move.w	$214e.w,RACER
	move.w	#3,MODE
	move.w	$2052.w,TTC
	tst.w	RESULT.w
	beq	title
	bsr.s	gbpid
	lea	TOP3,a0			; the player alone (GB id 8: an empty place)
	move.b	d0,(a0)+
	move.b	#8,(a0)+
	move.b	#8,(a0)
	bsr	podbg
	moveq	#19,d0
	bsr	ptext
	move.w	TTC,d0
	add.w	d0,d0
	lea	TTREC,a0
	move.w	TTTIME,d1
	cmp.w	(a0,d0.w),d1
	bcc.s	.nb
	move.w	d1,(a0,d0.w)
	moveq	#20,d0
	bsr	ptext
.nb:	bsr	podwt
	bra	ttsel

; d0 = the player's GB id ((1 - car) & 7)
gbpid:	moveq	#1,d0
	sub.w	$214e.w,d0
	and.w	#7,d0
	rts

; STAND = GB ids by SCORES (highest first, ties: the higher id, GB 02:74f5), PPOS / PTOT = the player's
stand:	lea	STAND,a2
	moveq	#0,d6
	moveq	#7,d5
.pl:	moveq	#-1,d3
	moveq	#0,d4
	moveq	#0,d2
	lea	SCORES,a0
.r:	btst	d2,d6
	bne.s	.nx
	move.w	(a0),d0
	cmp.w	d3,d0
	blt.s	.nx
	move.w	d0,d3
	move.w	d2,d4
.nx:	addq.l	#2,a0
	addq.w	#1,d2
	cmp.w	#8,d2
	bne.s	.r
	bset	d4,d6
	move.b	d4,(a2)+
	dbra	d5,.pl
	bsr.s	gbpid
	lea	STAND,a2
	moveq	#0,d1
.f:	cmp.b	(a2,d1.w),d0
	beq.s	.fd
	addq.w	#1,d1
	bra.s	.f
.fd:	addq.w	#1,d1
	move.w	d1,PPOS
	add.w	d0,d0
	lea	SCORES,a0
	move.w	(a0,d0.w),PTOT
	rts

; back from an ENDURANCE race (GB: 9 courses in a row, scenes $60 + 2j; the last racer left of each
; wins it): won (road.s RESULT 1) -> the next course's card and race; after the 9th the ending
; (GB 0:057e: the scenes of a won CRAZY CUP). Eliminated
; or quit -> retry (GB: "RETRY ? A=YES B=NO", the same course again)
endur:	move.w	$214e.w,RACER
	move.w	#1,MODE
	cmp.w	#1,RESULT.w
	beq.s	.won
	subq.w	#1,$214a.w
	bsr.s	.slot
	bra.s	retry
.won:	cmp.w	#9,$214a.w
	bcc.s	.done
	bsr.s	.slot
	bra	card
.done:	clr.w	$214a.w
	bra	ending
.slot:	move.w	$214a.w,d0		; SLOT = ENDSLOTS[courses won]
	add.w	d0,d0
	lea	ENDSLOTS,a0
	move.w	(a0,d0.w),SLOT
	rts

; ARCADE TIME OVER: the GB's "TIME OVER RETRY ? A=YES B=NO" sign falling (fall) -> d0 (podwt: bit 4
; A, 5 B)
tover:	move.w	LANG,d0
	bsr.s	fall
	bsr	podwt
	clr.w	RSON
	rts

; ENDURANCE eliminated: the GB's "RETRY ? A=YES B=NO" sign falling (fall), A = race it again, B =
; quit (title)
retry:	move.w	LANG,d0
	add.w	#PLANGS,d0
	bsr.s	fall
.lp:	bsr	waitpad
	btst	#4,d0			; A
	bne.s	.a
	btst	#5,d0			; B
	beq.s	.lp
	clr.w	RSON
	clr.w	$214a.w
	bra	title
.a:	clr.w	RSON
	bra	go

; d0 = sign (FSIGNS: TIME OVER per language, then RETRY): the GB's fall (tools/gbmenus.py tover,
; 30_menu.py fall), its tune: over a gradient (a screen) Dastardly's car drives in, the sign falls
; and crushes it (objects, per frame FALLTAB: the sign's lines on the top wy lines, then the car).
; Returns with the landed sign shown (RSON: the caller clears it).
fall:	move.w	#1,MSONG.w		; GB: bank $21 song 1
	lsl.w	#2,d0
	lea	FSIGNS,a0
	move.l	(a0,d0.w),d1
	move.l	#FSIGN,d2
	bsr	unpack
	lea	FCARS,a3
	move.l	#FCAR,d2
	moveq	#NFCAR-1,d3
.cu:	move.l	(a3),d1
	bsr	unpack
	add.l	#$1000,d2
	lea	10(a3),a3
	dbra	d3,.cu
	move.w	#T_FALL,d0
	bsr	show
	clr.w	$f00058			; BG black again (left white by a lost race: build.py)
	lea	FALLTAB,a4
	move.w	#NFALL-1,d6
	moveq	#0,d5			; the previous frame's wy
.fr:	lea	RAWB0,a1		; this frame's objects into the unpublished buffer
	cmpa.l	RAWPUB,a1
	bne.s	.bf
	lea	RAWB1,a1
.bf:	movea.l	a1,a5
	addq.l	#2,a1
	moveq	#0,d7
	move.w	(a4)+,d0		; wy
	tst.w	d5
	bne.s	.f1
	tst.w	d0
	beq.s	.f2
	move.w	#FXFALL,MSFXQ		; the sign starts falling
.f1:	cmp.w	#144,d0
	bne.s	.f2
	cmp.w	d0,d5
	beq.s	.f2
	move.w	#FXLAND,MSFXQ		; it lands
.f2:	move.w	d0,d5
	tst.w	d0
	beq.s	.ns
	move.w	#144,d1
	sub.w	d0,d1
	mulu	#160,d1
	add.l	#FSIGN,d1
	move.l	d1,(a1)+
	move.w	#20,(a1)+		; 160 px
	move.w	#20,(a1)+
	move.w	d0,(a1)+
	move.w	XTAB+512,(a1)+		; GB x 0
	move.w	#YP_FALL,(a1)+
	move.w	#1,(a1)+		; transparent: the gradient's line colours
	addq.w	#1,d7
.ns:	moveq	#0,d0
	move.w	(a4)+,d0		; car (-1: none)
	bmi.s	.nc
	lea	FCARS+4,a0
	move.w	d0,d1
	mulu	#10,d1
	adda.w	d1,a0
	moveq	#12,d1
	lsl.l	d1,d0
	add.l	#FCAR,d0
	move.l	d0,(a1)+
	move.w	(a0),(a1)+		; phrases
	move.w	(a0)+,(a1)+
	move.w	(a0)+,(a1)+		; rows
	move.w	(a4),d1			; GB x
	add.w	#256,d1
	add.w	d1,d1
	lea	XTAB,a2
	move.w	(a2,d1.w),(a1)+
	move.w	(a0),(a1)+		; YPOS
	move.w	#1,(a1)+
	addq.w	#1,d7
.nc:	addq.l	#2,a4
	move.w	d7,(a5)
	move.l	a5,RAWPUB
	move.w	#1,RSON
	bsr	waitpad
	dbra	d6,.fr
	rts

; this racer's text (LANG, RACER) -> RSTEXT; RSTXT entry (12 bytes): packed strip, start (the text
; enters at the right edge), period (its length), strip width (period + 168)
rstext:	move.w	RACER,d0
	bsr	rsidx
	move.w	LANG,d1
	mulu	#NRS,d1
	add.w	d1,d0
	mulu	#12,d0
	lea	RSTXT,a0
	adda.w	d0,a0
	move.l	(a0)+,d1
	move.w	(a0)+,TOFF
	move.w	(a0)+,TPERV
	move.w	(a0)+,TWV
	move.l	#RSTEXT,d2
	bra	unpack

; build this frame's racer select objects into the unpublished buffer, then publish it
rsframe:
	movem.l	d0-d7/a0-a5,-(sp)
	lea	RAWB0,a1
	cmpa.l	RAWPUB,a1
	bne.s	.bf
	lea	RAWB1,a1
.bf:	movea.l	a1,a5
	addq.l	#2,a1
	moveq	#0,d7			; objects
	move.w	FRC,d0			; scenery: moves right 1 px every 2 frames
	lsr.w	#1,d0
	neg.w	d0
	and.w	#255,d0
	move.w	#PH,d1
	move.l	#RSB,d2
	move.w	#YP_PANO,d3
	move.w	#PW,d4
	bsr	band
	move.w	FRC,d0			; road: 1 px per frame
	neg.w	d0
	and.w	#255,d0
	move.w	#RH,d1
	move.l	#RSROAD,d2
	move.w	#YP_ROAD,d3
	move.w	#PW,d4
	bsr	band
	move.w	TOFF,d0			; text: moves left
	move.w	#TH,d1
	move.l	#RSTEXT,d2
	move.w	#YP_TEXT,d3
	move.w	TWV,d4
	bsr	band
	moveq	#0,d0			; car image of this frame (48-frame cycle)
	move.w	FRC,d0
	divu	#48,d0
	swap	d0
	move.w	d0,d6			; cycle position
	move.w	TRT,d5
	bpl.s	.tr
	move.w	RACER,d0		; idle
	moveq	#0,d1
	bsr	porimg
	move.w	RACER,d0
	moveq	#0,d1
	bsr	carimg
	bra	.end
.tr:	move.w	RACER,d0		; old portrait: right 4 px/frame from t = 2
	move.w	d5,d1
	subq.w	#1,d1
	bpl.s	.p1
	moveq	#0,d1
.p1:	lsl.w	#2,d1
	bsr	porimg
	move.w	d5,d1			; new portrait: from 172, left 4 px/frame from t = 50
	sub.w	#49,d1
	bpl.s	.p2
	moveq	#0,d1
.p2:	lsl.w	#2,d1
	neg.w	d1
	add.w	#64,d1			; (offset from its place: 172 - 108)
	move.w	NEWR,d0
	bsr	porimg
	move.w	d5,d1			; old car: away 4 px/frame from t = 3
	subq.w	#2,d1
	bpl.s	.c1
	moveq	#0,d1
.c1:	lsl.w	#2,d1
	tst.w	TRD
	bpl.s	.c2
	neg.w	d1
.c2:	move.w	RACER,d0
	bsr	carimg
	moveq	#66,d1			; new car: arrives at t = 66 from the other side
	sub.w	d5,d1
	lsl.w	#2,d1
	tst.w	TRD
	bmi.s	.c3
	neg.w	d1
.c3:	move.w	NEWR,d0
	bsr	carimg
.end:	move.w	d7,(a5)
	move.l	a5,RAWPUB
	movem.l	(sp)+,d0-d7/a0-a5
	rts

; rsload: d0 = GB racer -> its image set unpacked into its slot (RSOBJS: packed blob, RAM)
rsload:	bsr.s	rsidx
	lsl.w	#3,d0
	lea	RSOBJS,a0
	move.l	(a0,d0.w),d1
	move.l	4(a0,d0.w),d2
	bra	unpack

; rsidx: d0 = GB racer -> d0 = its racer select images/text: a locked racer ($2150 bit clear)
; shows its silhouette set 8 + i (tools/gbmenus.py LOCKED = 1 3 5 7)
rsidx:	btst	d0,$2151.w
	bne.s	.u
	move.b	LKI(pc,d0.w),d0
.u:	rts
LKI:	dc.b	0,8,2,9,4,10,6,11

; d0 = racer, d1 = GB x offset: its portrait (RSIMG entry 0); carimg: its car image at cycle d6
porimg:	bsr.s	rsidx
	moveq	#0,d2
	bra.s	rsimg
carimg:	bsr.s	rsidx
	lea	RSSEQ,a0
	move.w	d0,d2
	mulu	#48,d2
	add.w	d6,d2
	moveq	#0,d3
	move.b	(a0,d2.w),d3
	move.w	d3,d2
	addq.w	#1,d2
rsimg:	mulu	#RSENT*12,d0		; d2 = entry (0 portrait, 1.. car images)
	mulu	#12,d2
	add.w	d2,d0
	lea	RSIMG,a0
	adda.w	d0,a0
	move.w	4(a0),d2		; width
	beq.s	.rx
	move.w	8(a0),d3		; GB x
	add.w	d1,d3
	cmp.w	#160,d3			; off screen: skipped
	bge.s	.rx
	move.w	d3,d4
	add.w	d2,d4
	ble.s	.rx
	cmp.w	#-256,d3
	blt.s	.rx
	move.l	(a0),(a1)+		; data
	lsr.w	#3,d2
	move.w	d2,(a1)+		; data width (phrases)
	move.w	d2,(a1)+		; shown width
	move.w	6(a0),(a1)+		; rows
	add.w	#256,d3
	add.w	d3,d3
	lea	XTAB,a2
	move.w	(a2,d3.w),(a1)+		; XPOS
	move.w	10(a0),(a1)+		; YPOS
	move.w	#1,(a1)+		; transparent
	addq.w	#1,d7
.rx:	rts

; band: d0 = first strip column, d1 = rows, d2 = strip address, d3 = YPOS, d4 = strip width (bytes)
band:	move.w	d0,d5
	and.w	#$fff8,d5
	ext.l	d5
	add.l	d2,d5
	move.l	d5,(a1)+		; data (phrase aligned)
	move.w	d4,d5
	lsr.w	#3,d5
	move.w	d5,(a1)+		; data width (phrases)
	move.w	#21,(a1)+		; shown: 168 px
	move.w	d1,(a1)+
	and.w	#7,d0			; the rest by XPOS (GB x = -rest)
	move.w	#256,d5
	sub.w	d0,d5
	add.w	d5,d5
	lea	XTAB,a2
	move.w	(a2,d5.w),(a1)+
	move.w	d3,(a1)+
	clr.w	(a1)+			; opaque
	addq.w	#1,d7
	rts

; SIGN SELECTS (GB challenge / TIME TRIAL course; tools/gbmenus.py signs, 30_menu.py signsel): the
; sign is an object over a background without it (per language: the header). Idle: the challenges
; show their courses' pictures in turn (SLIDES: picture, frames; CRAZY locked: one), the TIME TRIAL
; sign its course. Right: the GB's transition (STRANS, NTRANS frames from the GB: the old sign out to
; the right, the new one pulled in from the left by Muttley, one crop a frame, SCROPS). Left: TIME
; TRIAL the previous course at once (challenge: nothing, as the GB). A B C: this one; Option: back.
chal:	clr.w	SKIND
	bra.s	signsel
ttsel:	move.w	#1,SKIND
signsel:
	move.w	#2,MSONG.w
	move.w	LANG,d0
	tst.w	SKIND
	beq.s	.b0
	add.w	#PLANGS,d0
.b0:	add.w	#T_SBG,d0
	bsr	show
	move.l	#SIGNA,SPA
	move.l	#SIGNB,SPB
.cur:	bsr	sfirst			; SCUR, its slide show
	move.w	SCUR,d0
	move.l	SPA,d2
	bsr	sload
	move.w	#-1,STRF
	move.w	#1,RSON
.lp:	bsr	sframe
	bsr	waitpad
	move.w	STRF,d1
	bmi.s	.idle
	addq.w	#1,d1			; transition: no input
	cmp.w	#NTRANS,d1
	blo.s	.tn
	move.l	SPA,d2			; landed: the new sign is shown
	move.l	SPB,SPA
	move.l	d2,SPB
	move.w	SNEW,SCUR
	moveq	#-1,d1
.tn:	move.w	d1,STRF
	bra.s	.lp
.idle:	bsr	sslide
	btst	#3,d0			; Right: the next one, pulled in by Muttley
	beq.s	.nr
	move.w	#FXMOVE,MSFXQ
	tst.w	SKIND
	bne.s	.r1
	addq.w	#1,CHAL
	cmp.w	#3,CHAL
	bne.s	.r2
	clr.w	CHAL
	bra.s	.r2
.r1:	addq.w	#1,TTC
	cmp.w	#9,TTC
	bne.s	.r2
	clr.w	TTC
.r2:	bsr	sfirst
	move.w	SCUR,d0
	move.w	d0,SNEW
	move.l	SPB,d2
	bsr	sload
	clr.w	STRF
	bra	.lp
.nr:	btst	#2,d0			; Left: TIME TRIAL, the previous course at once
	beq.s	.nl
	tst.w	SKIND
	beq	.lp
	subq.w	#1,TTC
	bpl	.cur
	move.w	#8,TTC
	bra	.cur
.nl:	btst	#7,d0			; Option: back
	beq.s	.no
	clr.w	RSON
	bra	racer
.no:	and.w	#$70,d0
	beq	.lp
	tst.w	SKIND
	beq.s	.ch
	move.w	TTC,SLOT
	bra.s	.go
.ch:	move.w	CHAL,d0
	add.w	d0,d0
	lea	FIRST,a0
	move.w	(a0,d0.w),d0
	cmp.w	#2,CHAL			; CRAZY: locked until FUN and SUPER are won (GB)
	bne.s	.un
	btst	#2,CUPS+1
	beq	.lp
.un:	move.w	d0,SLOT
	clr.w	$2146.w			; challenge's 1st course
.go:	clr.w	RSON
	bra	card

; the choice's first sign -> SCUR, SSLD 0, STIM (its frames; 0 = no slide show)
sfirst:	clr.w	SSLD
	tst.w	SKIND
	beq.s	.c
	move.w	TTC,d0
	add.w	#10,d0
	move.w	d0,SCUR
	clr.w	STIM
	rts
.c:	bsr.s	slides
	move.w	2(a0),SCUR
	move.w	4(a0),STIM
	rts

; a0 = this challenge's SLIDES entry (word n, n x (sign, frames)): CRAZY unlocked = entry 3
slides:	move.w	CHAL,d1
	cmp.w	#2,d1
	bne.s	.e
	btst	#2,CUPS+1
	beq.s	.e
	moveq	#3,d1
.e:	mulu	#14,d1
	lea	SLIDES,a0
	adda.w	d1,a0
	rts

; idle challenge: the next picture when its time is up (loaded into SPB, then swapped)
sslide:	tst.w	SKIND
	bne.s	.e
	tst.w	STIM
	beq.s	.e
	subq.w	#1,STIM
	bne.s	.e
	movem.l	d0-d2/a0,-(sp)
	bsr.s	slides
	move.w	SSLD,d1
	addq.w	#1,d1
	cmp.w	(a0),d1
	blo.s	.s1
	moveq	#0,d1
.s1:	move.w	d1,SSLD
	lsl.w	#2,d1
	move.w	2(a0,d1.w),d0
	move.w	4(a0,d1.w),STIM
	move.w	d0,SCUR
	move.l	SPB,d2
	bsr.s	sload
	move.l	SPA,d2
	move.l	SPB,SPA
	move.l	d2,SPB
	movem.l	(sp)+,d0-d2/a0
.e:	rts

; d0 = sign, d2 = RAM: unpack it; a TIME TRIAL course's (10 + k): our record TTREC[k] over the
; GB's (TTDIG 8x8 cells at TTD0: the minutes, +16 / +24 the seconds; records only get better than
; the GB's (< 10'): one minutes digit)
sload:	movem.l	d0-d3/a0-a2,-(sp)
	move.w	d0,d3
	lsl.w	#2,d0
	lea	SIGNS,a0
	move.l	(a0,d0.w),d1
	bsr	unpack
	sub.w	#10,d3
	bmi.s	.e
	add.w	d3,d3
	lea	TTREC,a0
	moveq	#0,d1
	move.w	(a0,d3.w),d1
	divu	#60,d1			; seconds << 16 | minutes
	movea.l	d2,a1
	lea	TTD0(a1),a1
	move.w	d1,d3
	bsr.s	.dg
	clr.w	d1
	swap	d1
	divu	#10,d1			; units << 16 | tens
	lea	16(a1),a1
	move.w	d1,d3
	bsr.s	.dg
	swap	d1
	addq.l	#8,a1
	move.w	d1,d3
	bsr.s	.dg
.e:	movem.l	(sp)+,d0-d3/a0-a2
	rts
.dg:	lsl.w	#6,d3			; digit d3 -> the cell at a1
	lea	TTDIG,a2
	adda.w	d3,a2
	moveq	#7,d3
.r:	move.l	(a2)+,(a1)
	move.l	(a2)+,4(a1)
	lea	160(a1),a1
	dbra	d3,.r
	lea	-8*160(a1),a1
	rts

; this frame's sign select objects into the unpublished buffer, then published
sframe:	movem.l	d0-d7/a0-a5,-(sp)
	lea	RAWB0,a1
	cmpa.l	RAWPUB,a1
	bne.s	.bf
	lea	RAWB1,a1
.bf:	movea.l	a1,a5
	addq.l	#2,a1
	moveq	#0,d7
	move.w	STRF,d0
	bpl.s	.tr
	moveq	#0,d1			; idle: the sign at its place
	move.l	SPA,d2
	bsr	sobj
	bra.s	.pub
.tr:	mulu	#10,d0
	lea	STRANS,a3
	adda.w	d0,a3
	move.w	(a3)+,d1		; the old sign's x ($8000: none)
	move.l	SPA,d2
	bsr.s	sobj
	move.w	(a3)+,d1		; the new one's
	move.l	SPB,d2
	bsr.s	sobj
	move.w	(a3)+,d0		; Muttley's crop (-1: none)
	bmi.s	.pub
	lsl.w	#3,d0
	lea	SCROPS,a0
	adda.w	d0,a0
	move.l	(a0)+,d1
	move.w	(a0)+,d4		; width
	move.w	(a0)+,d5		; rows (read first: unpack uses a0)
	move.w	SPAR,d0		; 3 buffers: the lists are double-buffered (the one shown was built
	addq.w	#1,d0			; a frame earlier), so a crop is in use for 2 frames
	cmp.w	#3,d0
	bne.s	.cb
	moveq	#0,d0
.cb:	move.w	d0,SPAR
	mulu	#$2000,d0
	move.l	#CROPB,d2
	add.l	d0,d2
	bsr	unpack
	move.l	d2,(a1)+		; data
	lsr.w	#3,d4
	move.w	d4,(a1)+
	move.w	d4,(a1)+
	move.w	d5,(a1)+
	move.w	(a3)+,d1		; GB x
	add.w	#256,d1
	add.w	d1,d1
	lea	XTAB,a2
	move.w	(a2,d1.w),(a1)+
	move.w	(a3)+,(a1)+		; YPOS
	move.w	#1,(a1)+		; transparent
	addq.w	#1,d7
.pub:	move.w	d7,(a5)
	move.l	a5,RAWPUB
	movem.l	(sp)+,d0-d7/a0-a5
	rts

; d1 = GB x ($8000: none), d2 = sign RAM -> an object record at a1
sobj:	cmp.w	#$8000,d1
	beq.s	.sk
	move.l	d2,(a1)+
	move.w	#20,(a1)+		; 160 px
	move.w	#20,(a1)+
	move.w	#SROWS,(a1)+
	add.w	#256,d1
	add.w	d1,d1
	lea	XTAB,a2
	move.w	(a2,d1.w),(a1)+
	move.w	#YP_SIGN,(a1)+
	clr.w	(a1)+			; opaque
	addq.w	#1,d7
.sk:	rts

card:	move.w	#3,MSONG.w
	move.w	MODE,d0			; CARDS: MODE x 9 + SLOT (each mode's distance, as the GB)
	mulu	#9,d0
	add.w	SLOT,d0
	add.w	d0,d0
	lea	CARDS,a0
	move.w	(a0,d0.w),d0
	move.l	FRAMES,-(sp)		; the jingle's start
	bsr	showw			; faded in from white, as the GB
.lp:	bsr	waitpad			; the card stays until its jingle ends, as the GB (or a button)
	and.w	#$f0,d0
	bne.s	.cdx
	move.l	FRAMES,d0
	sub.l	(sp),d0
	cmp.l	#430,d0			; menu3.bin: 430 frames, then its tail loop
	bcs.s	.lp
	moveq	#0,d0
.cdx:	move.w	#-1,MSONG.w		; GB: silent from the jingle's end (PyBoy: 430 frames; the tail
	tst.w	d0			; loop, a held note, is never heard)
	bne.s	.nf
	bsr	fadew			; then it fades out to white (a button skips that too, as the GB)
.nf:	addq.l	#4,sp
	bra	go

; ARCADE qualified: d7 = the podium's 2nd message (PODMSG kind): 4 next challenge, after a
; challenge's 3rd course its cup (CUPS: bit 0 FUN, 1 SUPER, 2 CRAZY unlocked = both won: kinds 7 / 9
; "Get ready for the CRAZY CUP"), CRAZY: 10, or 11-14 when it unlocks a racer (UNLK, GB 02:72f7)
cupmsg:	moveq	#4,d7
	cmp.w	#3,$2146.w
	bcs.s	.e
	move.w	CHAL,d0
	cmp.w	#2,d0
	beq.s	.cz
	moveq	#1,d1
	lsl.w	d0,d1
	or.w	d1,CUPS
	moveq	#6,d7
	add.w	d0,d7
	add.w	d0,d7
	move.w	CUPS,d1
	and.w	#3,d1
	cmp.w	#3,d1
	bne.s	.e
	btst	#2,CUPS+1
	bne.s	.e
	bset	#2,CUPS+1
	addq.w	#1,d7
	rts
.cz:	moveq	#10,d7
	lea	UNLK,a0			; per GB car: car unlocked (-1 none), message
	move.w	RACER,d0
	lsl.w	#2,d0
	move.w	(a0,d0.w),d1
	bmi.s	.e
	move.w	$2150.w,d2
	btst	d1,d2
	bne.s	.e
	bset	d1,d2
	move.w	d2,$2150.w
	move.w	2(a0,d0.w),d7
.e:	rts

; GB 06:4000 after the podium: the PASSWORD screen (scene $7f + code) when the CRAZY CUP was announced
; (CUPK 7 / 9) or a racer unlocked (11-14): code = the racers unlocked (Dastardly, Perfect, Red Max,
; Army Surplus = $2150 bits 1 3 7 5 = GB CAD5 bits 0 6 2 4: 02:737b); a button ends it
pwshow:	move.w	CUPK,d0
	cmp.w	#7,d0
	beq.s	.pw
	cmp.w	#9,d0
	beq.s	.pw
	cmp.w	#11,d0
	blo.s	.e
	cmp.w	#14,d0
	bhi.s	.e
.pw:	move.w	#1,MSONG.w		; GB: bank $21 song 1
	moveq	#0,d0
	move.w	$2150.w,d1
	btst	#1,d1
	beq.s	.b1
	bset	#0,d0
.b1:	btst	#3,d1
	beq.s	.b2
	bset	#1,d0
.b2:	btst	#7,d1
	beq.s	.b3
	bset	#2,d0
.b3:	btst	#5,d1
	beq.s	.b4
	bset	#3,d0
.b4:	add.w	#T_PW,d0
	bsr	show
.wt:	bsr	waitpad
	and.w	#$f0,d0
	beq.s	.wt
.e:	rts

; CRAZY CUP, ENDURANCE or CHAMPIONSHIP won (GB scenes $78-$7b, after the podium / PASSWORD; tools/gbending.py): white, the
; player's ending (scenery, its car, its text: ELEN frames), credits (from white: the clip ECLIP, then
; NCRED pages of 256 frames, the last CREDLAST; A B C or Option: THE END at once), THE END (NTEND
; frames), then the title. The scenes' objects: efr, as raw objects (RSON)
ending:	move.w	#T_WHITE,d0
	bsr	show
	move.w	#ESONG,MSONG.w
	move.l	#EBLOB,d1		; scenery
	move.l	#EBR,d2
	bsr	unpack
	move.w	RACER,d0		; its car
	mulu	#12,d0
	lea	ECAR,a2
	adda.w	d0,a2
	move.l	(a2)+,d1
	move.l	#ECR,d2
	bsr	unpack
	move.l	(a2)+,EIM
	move.l	(a2)+,ESQ
	move.w	LANG,d0			; its text (12 bytes: packed, frames, width, start)
	lsl.w	#3,d0
	add.w	RACER,d0
	mulu	#12,d0
	lea	ETXT,a2
	adda.w	d0,a2
	move.l	(a2)+,d1
	move.l	#ETR,d2
	bsr	unpack
	move.l	d2,ETX
	move.w	(a2)+,ELEN
	move.w	(a2)+,ETW
	move.w	(a2)+,ETF
	move.l	#ESCN,ESC
	move.l	#EDESC,EDSC
	moveq	#15,d5			; white (GB ~20 frames)
.w0:	bsr	waitpad
	dbra	d5,.w0
	clr.w	EFR
	move.w	#T_EBG,d0
	bsr	show
	bsr	efr
	move.w	#1,RSON
.el:	bsr	waitpad
	addq.w	#1,EFR
	move.w	EFR,d0
	cmp.w	ELEN,d0
	bhs.s	.cr
	bsr	efr
	bra.s	.el
.cr:	clr.w	RSON			; credits
	move.w	#T_WHITE,d0
	bsr	show
	lea	ECLIP,a2
	move.l	(a2)+,d1
	move.l	#OVL,d2
	bsr	unpack
	move.l	(a2)+,CLIPPAL
	move.w	(a2)+,CLIPF
	move.w	(a2)+,CLIPN
	clr.w	CF
	move.l	#OVL,CURPIX
	move.w	#1,CLIPON
.cf:	bsr	waitpad
	and.w	#$f0,d0
	bne.s	.te
	move.w	CF,d0
	cmp.w	CLIPF,d0
	blo.s	.cf
	clr.w	CLIPON
	moveq	#0,d6			; page
.pg:	move.w	d6,d0
	add.w	#T_CRED,d0
	bsr	show
	move.w	#256,d5
	cmp.w	#NCRED-1,d6
	bne.s	.pf
	move.w	#CREDLAST,d5
.pf:	bsr	waitpad
	and.w	#$f0,d0
	bne.s	.te
	subq.w	#1,d5
	bne.s	.pf
	addq.w	#1,d6
	cmp.w	#NCRED,d6
	blo.s	.pg
.te:	clr.w	CLIPON			; THE END
	move.w	#TSONG,MSONG.w
	move.l	#TBLOB,d1
	move.l	#TBR,d2
	bsr	unpack
	lea	TSPR,a2
	move.l	(a2)+,d1
	move.l	#TSR,d2
	bsr	unpack
	move.l	(a2)+,EIM
	move.l	(a2)+,ESQ
	move.l	#TSCN,ESC
	move.l	#TDESC,EDSC
	clr.l	ETX
	clr.w	EFR
	move.w	#T_TBG,d0
	bsr	show
	bsr	efr
	move.w	#1,RSON
.tl:	bsr	waitpad
	addq.w	#1,EFR
	cmp.w	#NTEND,EFR
	bhs.s	.tq
	bsr	efr
	bra.s	.tl
.tq:	clr.w	RSON
	bra	title

; ending scenes: frame EFR's objects into the unpublished raw buffer, then publish it: the 2 scenery
; bands (EDSC; their columns from ESC), the text band (ETX: column EFR - ETF, from ETF: the GB's), the
; sprite image (ESQ / EIM)
efr:	movem.l	d0-d7/a0-a5,-(sp)
	lea	RAWB0,a1
	cmpa.l	RAWPUB,a1
	bne.s	.bf
	lea	RAWB1,a1
.bf:	movea.l	a1,a5
	addq.l	#2,a1
	moveq	#0,d7			; objects
	movea.l	ESC,a3
	move.w	EFR,d0
	lsl.w	#2,d0
	adda.w	d0,a3
	movea.l	EDSC,a4
	moveq	#1,d6
.bd:	move.w	(a3)+,d0		; band: d0 column, d1 rows, d2 strip, d3 YPOS, d4 width
	move.l	(a4)+,d2
	move.w	(a4)+,d4
	move.w	(a4)+,d1
	move.w	(a4)+,d3
	bsr	band
	dbra	d6,.bd
	move.l	ETX,d2
	beq.s	.nt
	move.w	EFR,d0
	sub.w	ETF,d0
	bmi.s	.nt			; the bar blank until the GB writes its first letters
	move.w	#ETH,d1
	move.w	#YP_ETXT,d3
	move.w	ETW,d4
	bsr	band
.nt:	movea.l	ESQ,a3
	moveq	#0,d0
	move.w	EFR,d0
	mulu	#6,d0
	adda.l	d0,a3
	move.w	(a3)+,d0		; image
	bmi.s	.ns
	lsl.w	#3,d0
	movea.l	EIM,a4
	adda.w	d0,a4
	move.l	(a4)+,(a1)+		; data
	move.w	(a4)+,d2		; width (px)
	lsr.w	#3,d2
	move.w	d2,(a1)+		; data width (phrases)
	move.w	d2,(a1)+		; shown width
	move.w	(a4)+,(a1)+		; rows
	move.w	(a3)+,(a1)+		; XPOS
	move.w	(a3)+,(a1)+		; YPOS
	move.w	#1,(a1)+		; transparent
	addq.w	#1,d7
.ns:	move.w	d7,(a5)
	move.l	a5,RAWPUB
	movem.l	(sp)+,d0-d7/a0-a5
	rts

; GB end-of-race podium (02:724e): background, the 3 leading racers (road.s TOP3: GB ids, places
; 1-3), then the box types (6 frames a character, a line scrolls up when the box is full) the
; place's message (RPOS: 1-3, else "number" + the place) and message d7; then waits for A, B, C or
; Option -> d0 (bit 4 A, 5 B)
podium:	move.w	d7,-(sp)
	bsr	podbg
	bsr.s	pplace
	move.w	(sp)+,d0
	bsr	ptext
; waits for A, B, C or Option -> d0 (bit 4 A, 5 B)
podwt:	bsr	waitpad
	and.w	#$f0,d0
	beq.s	podwt
	rts

; the place's message (RPOS: 1-3, else "number" + the place)
pplace:	move.w	RPOS,d0
	subq.w	#1,d0
	cmp.w	#$ff,RESULT.w		; TIME out: "Too bad, ... number N" whatever the place
	beq.s	.lo
	cmp.w	#3,d0
	bls	ptext
.lo:	moveq	#3,d0
	bra	ptext

; the podium's background and the 3 leading racers shown -> a1 the screen, d4 / d5 box line, column
podbg:	move.w	#7,MSONG.w
	move.l	#PODBG,d1
	move.l	BACK,d2
	bsr	unpack
	movea.l	d2,a1			; the screen (512-byte palette, 160x144 pixels)
	moveq	#0,d6
.ch:	moveq	#0,d0
	lea	TOP3,a0
	move.b	(a0,d6.w),d0
	mulu	#3,d0
	add.w	d6,d0
	moveq	#11,d1
	lsl.l	d1,d0
	lea	PODCH,a2
	adda.l	d0,a2
	lea	PODXY,a3
	move.w	d6,d1
	add.w	d1,d1
	move.w	(a3,d1.w),d1
	lea	512(a1),a4
	adda.w	d1,a4
	moveq	#63,d2
.r:	moveq	#7,d3
.c:	move.l	(a2)+,(a4)+
	dbra	d3,.c
	lea	128(a4),a4
	dbra	d2,.r
	addq.w	#1,d6
	cmp.w	#3,d6
	bne.s	.ch
	move.l	a1,PEND			; shown at the next VBlank (as show)
.w2:	tst.l	PEND
	bne.s	.w2
	move.l	FRONT,BACK
	move.l	a1,FRONT
	moveq	#0,d4			; box line, column
	moveq	#0,d5
	clr.l	SUBRET
	rts

; types message kind d0 (this language) into the box (a1 screen, d4 line, d5 column); codes: 0 new
; line, 1 end, 2 the place (RPOS), 4-6 TIME TRIAL / 7-$19 CHAMPIONSHIP values (subst); a button
; held types faster
ptext:	mulu	#PLANGS,d0
	add.w	LANG,d0
	lsl.w	#2,d0
	lea	PODMSG,a0
	movea.l	(a0,d0.w),a5
.n:	moveq	#0,d0
	move.b	(a5)+,d0
	cmp.b	#1,d0
	bne.s	.c
	move.l	SUBRET,d0		; a substitution's end: back to the message
	beq.s	.e
	movea.l	d0,a5
	clr.l	SUBRET
	bra.s	.n
.c:	tst.b	d0
	bne.s	.g
	addq.w	#1,d4			; end of line
	moveq	#0,d5
	bra.s	.n
.g:	cmp.b	#2,d0
	bne.s	.sb
	move.w	RPOS,d0
	add.w	#$30,d0			; the place
	bra.s	.f
.sb:	cmp.b	#4,d0
	bcs.s	.f
	cmp.b	#$19,d0
	bhi.s	.f
	bsr	subst
	bra.s	.n
.f:	cmp.w	#3,d4
	bcs.s	.dd
	bsr	pscroll
	moveq	#2,d4
.dd:	bsr	glyph
	addq.w	#1,d5
	moveq	#5,d6
.fr:	bsr	waitpad
	move.w	PADOLD,d0
	and.w	#$f0,d0
	bne	.n
	dbra	d6,.fr
	bra	.n
.e:	rts

; GB code d0 -> SUBBUF (ending with 1), typed next (a5; SUBRET = the message): TIME TRIAL 4 the
; time MM'SS, 5 / 6 the Turbo bonuses in the race (TTW) / picked up (2 digits); CHAMPIONSHIP 7 the
; race's points (3 digits), 8 the place, 9 the total, $19 - 2 (n - 1) / $18 - 2 (n - 1) the score /
; name (PNAMES, this language) of NUMBER n (STAND)
subst:	move.l	a5,SUBRET
	lea	SUBBUF,a5
	movea.l	a5,a2
	cmp.b	#7,d0
	bcc.s	.ch
	move.w	TTPICK,d1
	cmp.b	#6,d0
	beq.s	.n2
	lea	TTW(pc),a3
	move.w	TTC,d1
	move.b	(a3,d1.w),d1
	and.w	#$ff,d1
	cmp.b	#5,d0
	beq.s	.n2
	moveq	#0,d1
	move.w	TTTIME,d1
	divu	#60,d1
	bsr.s	.d2
	move.b	#$27,(a2)+		; '
	swap	d1
.n2:	bsr.s	.d2
	bra	.end
.d2:	moveq	#0,d2			; d1.w 0-99 -> 2 digits
	move.w	d1,d2
	divu	#10,d2
	add.b	#'0',d2
	move.b	d2,(a2)+
	swap	d2
	add.b	#'0',d2
	move.b	d2,(a2)+
	rts
.ch:	move.w	PPTS,d1
	cmp.b	#7,d0
	beq.s	.n3
	move.w	PTOT,d1
	cmp.b	#9,d0
	beq.s	.n3
	cmp.b	#8,d0
	bne.s	.st
	move.w	PPOS,d1
	add.b	#'0',d1
	move.b	d1,(a2)+
	bra.s	.end
.st:	moveq	#$19,d1
	sub.w	d0,d1
	move.w	d1,d2
	lsr.w	#1,d2
	lea	STAND,a3
	moveq	#0,d3
	move.b	(a3,d2.w),d3
	btst	#0,d1
	bne.s	.nm
	add.w	d3,d3
	lea	SCORES,a3
	move.w	(a3,d3.w),d1
.n3:	and.l	#$ffff,d1
	divu	#100,d1
	add.b	#'0',d1
	move.b	d1,(a2)+
	clr.w	d1
	swap	d1
	divu	#10,d1
	add.b	#'0',d1
	move.b	d1,(a2)+
	swap	d1
	add.b	#'0',d1
	move.b	d1,(a2)+
.end:	move.b	#1,(a2)+
	rts
.nm:	mulu	#PLANGS,d3
	add.w	LANG,d3
	lsl.w	#2,d3
	lea	PNAMES,a3
	movea.l	(a3,d3.w),a3
.cp:	move.b	(a3)+,(a2)+
	cmp.b	#1,-1(a2)
	bne.s	.cp
	rts
TTW:	dc.b	16,20,14,20,14,15,13,14,13,0	; GB CB21: Turbo bonuses per TIME TRIAL course

; character d0 at box line d4, column d5 (8x8 opaque, from (8, 120))
glyph:	sub.w	#$20,d0
	lsl.w	#6,d0
	lea	PODFONT,a2
	adda.w	d0,a2
	move.w	d4,d1
	lsl.w	#3,d1
	add.w	#120,d1
	mulu	#160,d1
	move.w	d5,d2
	lsl.w	#3,d2
	addq.w	#8,d2
	add.w	d2,d1
	lea	512(a1),a4
	adda.l	d1,a4
	moveq	#7,d2
.r:	move.l	(a2)+,(a4)+
	move.l	(a2)+,(a4)+
	lea	152(a4),a4
	dbra	d2,.r
	rts

; the box's 3 lines up by one (x 8-151, y 120-143), the last line cleared
pscroll: lea	120*160+520(a1),a4
	lea	1280(a4),a2
	moveq	#15,d2
.r:	moveq	#35,d3
.c:	move.l	(a2)+,(a4)+
	dbra	d3,.c
	lea	16(a2),a2
	lea	16(a4),a4
	dbra	d2,.r
	move.l	#BOXW*$01010101,d1
	moveq	#7,d2
.k:	moveq	#35,d3
.z:	move.l	d1,(a4)+
	dbra	d3,.z
	lea	16(a4),a4
	dbra	d2,.k
	rts

go:	clr.w	OBJON
	move.w	#1,$2058.w		; GB: one pass of the course (Burnout laps)
	move.w	#$7fff,CDF		; hud.s: no countdown until the race's cdstart
	clr.w	STW			; hud.s: the GB's start wipe from the race's first frame
	move.w	#$ffff,$f00058		; BG white while the race loads (the GB's white before its wipe)
	clr.w	RESULT.w		; road.s
	move.w	MODE,d0			; $2152 = course set (20_tracks.py SETS, road.s): MSET[MODE]
	lea	MSET(pc),a0
	move.b	(a0,d0.w),d0
	ext.w	d0
	move.w	d0,$2152.w
	move.w	RACER,d0
	move.w	d0,$214e.w		; GB car (10_cars carpal, HUD)
	cmp.w	#7,d0
	bne.s	.gb
	moveq	#2,d0			; Red Max: Burnout's bikes 0-6 (stats tables): Ruffcut's
.gb:	move.w	d0,$204e.w		; Burnout bike (stats)
	move.w	SLOT,$2052.w
	clr.w	$204c.w			; Burnout mode: 0 = race, 3 = alone (TIME TRIAL)
	move.w	CHAL,$2148.w		; ARCADE: one more course of the challenge (gbmenu: the next one)
	tst.w	MODE
	bne.s	.g0
	addq.w	#1,$2146.w
.g0:	cmp.w	#1,MODE
	bne.s	.g2
	addq.w	#1,$214a.w		; ENDURANCE: one more course raced
.g2:	cmp.w	#2,MODE
	bne.s	.g3
	addq.w	#1,$214c.w		; CHAMPIONSHIP: one more course raced
.g3:
	cmp.w	#3,MODE
	bne.s	.g1
	move.w	#3,$204c.w
.g1:
	clr.w	$1f13a			; title fade level 0: its screen stays black
	lea	$1a0000,a0		; RAM the race reads before writing (up to the boot module's samples):
	move.w	#($1c20cc-$1a0000)/4-1,d0 ; zero, as Virtual Jaguar's (BigPEmu: random, the race never
.z:	clr.l	(a0)+			; started); shortcut: only this range, found by filling VJ's RAM with
	dbra	d0,.z			; garbage (in use at boot: cleared here)
	clr.l	$1f19c			; the title's ISR must not restart its GPU program: our unpacks left the
	move.w	#-1,$90b8		; depacker at $f03000 (its OP interrupt would run into it: white crash);
	move.l	#$1f200,$1f1f8		; its STOP list from the first VBlank (as $a42c does later)
	move.l	SAVEISR,$100.w
	jmp	$a3a4			; title module: start the race (music load, return to the boot loop)

; this language's OPTIONS patches -> PATCH (RAM)
patches:
	move.w	LANG,d0
	lsl.w	#2,d0
	lea	PBLOBS,a0
	move.l	(a0,d0.w),d1
	move.l	#PATCH,d2
	bra	unpack

; OPTIONS: cursor OC (rows DIFFICULTY SPEED PASSWORD EXIT), DIFFICULTY (GB order PRO KAMIKAZE BABY
; -> Burnout $204a 1 2 0), SPEED (KMH MPH: shown only, Burnout has no unit option), PASSWORD (GB
; 01:70bb: A B C or Right types it: 7 letters under it, the cursor's blinking 8 frames of 16; Up /
; Down its letter, Left / Right the cursor, both wrapping; A B C Option: the end, checked against
; PWTAB (GB 01:7126): a match unlocks its racers and the CRAZY Cup (both cups won), then the title;
; else back to the menu, the line gone). Sounds (GB 01:70cc-7213): FXMOVE the cursor, the letters;
; FXSET a value changed, PASSWORD typed, a wrong password. The sign first falls in as the TIME OVER
; one (fall, its tune and sounds: GB, tools/gbmenus.py tover 'opt').
; Objects: the 4 cursor cars + the 2 values (OPTREC: 13 records per language) + the letters.
options:
	move.w	LANG,d0
	add.w	#2*PLANGS,d0		; FSIGNS: TIME OVER, RETRY, then OPTIONS per language
	bsr	fall
	clr.w	RSON
	clr.w	PWE
	clr.w	PWC
	bsr	patches
	move.w	LANG,d0
	add.w	#T_OPT,d0
	bsr	show
	move.w	#3,OC
.ob:	move.w	LANG,d0
	mulu	#130,d0
	lea	OPTREC,a2
	adda.w	d0,a2
	lea	OBJREC,a1
	move.w	#6,(a1)+
	moveq	#3,d1			; cars: selected on row OC, grey elsewhere
.oc:	moveq	#3,d0
	sub.w	d1,d0			; row
	move.w	d0,d2
	mulu	#10,d0
	cmp.w	OC,d2
	bne.s	.g
	lea	(a2,d0.w),a0
	bra.s	.c
.g:	lea	40(a2,d0.w),a0
.c:	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.w	(a0)+,(a1)+
	dbra	d1,.oc
	move.w	DIFV,d0
	mulu	#10,d0
	lea	80(a2,d0.w),a0
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.w	(a0)+,(a1)+
	move.w	SPDU,d0
	mulu	#10,d0
	lea	110(a2,d0.w),a0
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	move.w	(a0)+,(a1)+
	tst.w	PWE
	beq.s	.on
	move.w	LANG,d3			; the letters: image PWIMG + LANG x PWNP + letter
	mulu	#PWNP,d3
	add.w	#PWIMG,d3
	lea	PWB,a0
	lea	PWXT,a3
	moveq	#6,d2			; records
	moveq	#0,d1			; cell
.pl:	cmp.w	PWC,d1			; GB 01:7175: the cursor's letter hidden while FF9E bit 3 is clear
	bne.s	.ps
	btst	#3,FRAMES+3
	beq.s	.pn
.ps:	moveq	#0,d0
	move.b	(a0,d1.w),d0
	add.w	d3,d0
	move.w	d0,(a1)+
	clr.w	(a1)+
	move.w	#8,(a1)+
	move.w	(a3),(a1)+
	move.w	#PWY,(a1)+
	addq.w	#1,d2
.pn:	addq.l	#2,a3
	addq.w	#1,d1
	cmp.w	#7,d1
	bne.s	.pl
	move.w	d2,OBJREC
.on:	move.w	#1,OBJON
.lp:	bsr	waitpad
	tst.w	PWE
	bne	.pw
	btst	#0,d0
	beq.s	.nu
	move.w	#FXMOVE,MSFXQ
	subq.w	#1,OC
	bpl	.ob
	move.w	#3,OC
	bra	.ob
.nu:	btst	#1,d0
	beq.s	.nd
	move.w	#FXMOVE,MSFXQ
	addq.w	#1,OC
	cmp.w	#4,OC
	bne	.ob
	clr.w	OC
	bra	.ob
.nd:	move.w	d0,d1
	and.w	#$0c,d1			; Left / Right
	beq.s	.na
	tst.w	OC
	bne.s	.sp
	move.w	#FXSET,MSFXQ
	btst	#3,d0			; DIFFICULTY: Right = next, Left = previous (3 values)
	beq.s	.dl
	addq.w	#1,DIFV
	cmp.w	#3,DIFV
	bne.s	.ds
	clr.w	DIFV
	bra.s	.ds
.dl:	subq.w	#1,DIFV
	bpl.s	.ds
	move.w	#2,DIFV
.ds:	move.w	DIFV,d0
	lea	DIFMAP(pc),a0
	move.b	(a0,d0.w),d0
	ext.w	d0
	move.w	d0,$204a.w
	bra	.ob
.sp:	cmp.w	#1,OC
	bne	.na			; (PASSWORD: Right types it)
	move.w	#FXSET,MSFXQ
	eor.w	#1,SPDU
	move.w	SPDU,$2144.w
	bra	.ob
.na:	btst	#7,d0			; Option: back
	bne.s	.ex
	move.w	d0,d1
	and.w	#$70,d1
	cmp.w	#2,OC			; PASSWORD: A B C or Right (GB 01:7208)
	bne.s	.nw
	and.w	#$78,d0
	beq	.lp
	move.w	#FXSET,MSFXQ
	move.w	#1,PWE
	bra	.ob
.nw:	tst.w	d1
	beq	.lp
	cmp.w	#3,OC			; EXIT
	bne	.lp
.ex:	clr.w	OBJON
	bra	title
.pw:	lea	PWB,a0			; typing the password
	move.w	PWC,d1
	move.w	d0,d2
	and.w	#$0f,d2			; Up Down Left Right: GB 01:70cc-710e
	beq.s	.pm
	move.w	#FXMOVE,MSFXQ
.pm:
	btst	#0,d0			; Up: the next letter
	beq.s	.p1
	addq.b	#1,(a0,d1.w)
	cmp.b	#26,(a0,d1.w)
	bne	.ob
	clr.b	(a0,d1.w)
	bra	.ob
.p1:	btst	#1,d0			; Down: the previous one
	beq.s	.p2
	subq.b	#1,(a0,d1.w)
	bpl	.ob
	move.b	#25,(a0,d1.w)
	bra	.ob
.p2:	btst	#3,d0			; Right
	beq.s	.p3
	addq.w	#1,d1
	cmp.w	#7,d1
	bne.s	.pc
	moveq	#0,d1
	bra.s	.pc
.p3:	btst	#2,d0			; Left
	beq.s	.p4
	subq.w	#1,d1
	bpl.s	.pc
	moveq	#6,d1
.pc:	move.w	d1,PWC
	bra	.ob
.p4:	and.w	#$f0,d0			; A B C Option: the end (GB: A B Select Start)
	beq	.ob			; (the blink)
	clr.w	PWE
	clr.w	PWC
	lea	PWTAB,a1
	moveq	#NPW-1,d2
.pt:	moveq	#6,d1
.pk:	move.b	(a0,d1.w),d3
	cmp.b	(a1,d1.w),d3
	dbne	d1,.pk
	beq.s	.ok
	addq.l	#8,a1
	dbra	d2,.pt
	move.w	#FXSET,MSFXQ		; no match (GB 01:714b): the menu, the line gone
	bra	.ob
.ok:	moveq	#0,d0
	move.b	7(a1),d0
	move.w	d0,$2150.w		; racers unlocked (GB $CAD5)
	or.w	#7,CUPS			; FUN and SUPER won: CRAZY unlocked (GB CB03 / CB04)
	clr.w	OBJON
	bra	title
DIFMAP:	dc.b	1,2,0,0			; GB order -> Burnout $204a
DIFINV:	dc.b	2,0,1,0			; Burnout $204a -> GB order
MSET:	dc.b	1,2,3,0			; title mode (ARCADE ENDURANCE CHAMPIONSHIP TIME TRIAL) -> course set
CHPTS:	dc.w	100,80,60,40,30,20,10,0	; CHAMPIONSHIP points by place (GB)

; d1 = packed source, d2 = destination: the game's GPU unpacker (trap #1), waits for the end
unpack:	lea	$3000.w,a6
	movea.l	a6,a0
	move.l	d1,(a0)+
	move.l	d2,(a0)+
	move.l	#-1,(a0)+
	trap	#1
.w1:	tst.b	$3.w
	bne.s	.w1
	tst.b	$3.w
	bne.s	.w1
	rts

; d0 = screen id: unpack it into the back buffer, show it at the next VBlank, swap buffers
show:	lea	SCREENS,a0
	lsl.w	#2,d0
	move.l	(a0,d0.w),d1
	move.l	BACK,d2
	bsr.s	unpack
	move.l	d2,PEND
.w2:	tst.l	PEND
	bne.s	.w2
	move.l	FRONT,BACK
	move.l	d2,FRONT
	rts

; d0 = screen id: shown faded in from white (GB course cards): its palette is kept in FADEPAL and
; the screen shown white, then 6 steps of 10 frames (white mixed in 5/6 .. 0)
showw:	lea	SCREENS,a0
	lsl.w	#2,d0
	move.l	(a0,d0.w),d1
	move.l	BACK,d2
	bsr	unpack
	movea.l	d2,a0
	lea	FADEPAL,a1
	move.w	#255,d1
.sv:	move.w	(a0),(a1)+
	move.w	#$ffff,(a0)+		; white (RGB, VARMOD bit 0)
	dbra	d1,.sv
	move.l	d2,PEND
.w2:	tst.l	PEND
	bne.s	.w2
	move.l	FRONT,BACK
	move.l	d2,FRONT
	moveq	#5,d6			; white share 5/6 .. 0
.st:	moveq	#9,d5
.fw:	move.l	FRAMES,d1
.wf:	cmp.l	FRAMES,d1
	beq.s	.wf
	dbra	d5,.fw
	lea	FADEPAL,a0
	lea	$f00400,a1
	move.w	#255,d4
.pc:	move.w	(a0)+,d0
	moveq	#0,d3			; R5 B5 G5 1: each field + (31 - field) * d6 / 6
	move.w	d0,d1
	lsr.w	#8,d1
	lsr.w	#3,d1
	bsr.s	.mix
	lsl.w	#5,d3
	or.w	d1,d3
	move.w	d0,d1
	lsr.w	#6,d1
	and.w	#31,d1
	bsr.s	.mix
	lsl.w	#5,d3
	or.w	d1,d3
	move.w	d0,d1
	lsr.w	#1,d1
	and.w	#31,d1
	bsr.s	.mix
	lsl.w	#5,d3
	or.w	d1,d3
	add.w	d3,d3
	addq.w	#1,d3
	move.w	d3,(a1)+
	dbra	d4,.pc
	dbra	d6,.st
	rts
.mix:	moveq	#31,d2
	sub.w	d1,d2
	mulu	d6,d2
	divu	#6,d2
	add.w	d2,d1
	rts

; the course card fades out to white as the GB's (PyBoy frames 4817-4877, after its jingle): 30 steps
; of 2 frames, each channel + 8 (RGB16 field + 1, up to 31) from the card's palette (FADEPAL, showw)
fadew:	moveq	#1,d6
.st:	moveq	#1,d5
.fw:	move.l	FRAMES,d1
.wf:	cmp.l	FRAMES,d1
	beq.s	.wf
	dbra	d5,.fw
	lea	FADEPAL,a0
	lea	$f00400,a1
	move.w	#255,d4
.pc:	move.w	(a0)+,d0		; R5 B5 G5 1
	move.w	d0,d1
	lsr.w	#8,d1
	lsr.w	#3,d1
	bsr.s	.up
	move.w	d1,d3
	lsl.w	#5,d3
	move.w	d0,d1
	lsr.w	#6,d1
	and.w	#31,d1
	bsr.s	.up
	or.w	d1,d3
	lsl.w	#5,d3
	move.w	d0,d1
	lsr.w	#1,d1
	and.w	#31,d1
	bsr.s	.up
	or.w	d1,d3
	add.w	d3,d3
	addq.w	#1,d3
	move.w	d3,(a1)+
	dbra	d4,.pc
	addq.w	#1,d6
	cmp.w	#31,d6
	bne.s	.st
	rts
.up:	add.w	d6,d1
	cmp.w	#31,d1
	bls.s	.ok
	moveq	#31,d1
.ok:	rts

; waits for the next frame -> d0 = buttons newly pressed: 0 Up 1 Down 2 Left 3 Right 4 A 5 B 6 C 7 Option
waitpad:
	move.l	FRAMES,d1
.wt:	cmp.l	FRAMES,d1
	beq.s	.wt
	moveq	#0,d0
	move.w	#$81fe,$f14000
	move.l	$f14000,d1
	not.l	d1
	btst	#24,d1
	beq.s	.k1
	bset	#0,d0
.k1:	btst	#25,d1
	beq.s	.k2
	bset	#1,d0
.k2:	btst	#26,d1
	beq.s	.k3
	bset	#2,d0
.k3:	btst	#27,d1
	beq.s	.k4
	bset	#3,d0
.k4:	btst	#1,d1
	beq.s	.k5
	bset	#4,d0
.k5:	move.w	#$81fd,$f14000
	move.l	$f14000,d1
	btst	#1,d1
	bne.s	.k6
	bset	#5,d0
.k6:	move.w	#$81fb,$f14000
	move.l	$f14000,d1
	btst	#1,d1
	bne.s	.k7
	bset	#6,d0
.k7:	move.w	#$81f7,$f14000
	move.l	$f14000,d1
	btst	#1,d1
	bne.s	.k8
	bset	#7,d0
.k8:	move.w	PADOLD,d1
	move.w	d0,PADOLD
	not.w	d1
	and.w	d1,d0
	rts

; a0 = slot, d0 = 160x144 8 bpp data, d2 = phrase 2 high -> one screen object (link: next slot)
scrobj:	lsl.l	#8,d0			; DATA = address >> 3, at bit 11 of the high long
	move.l	a0,d1
	add.l	#32,d1
	lsr.l	#3,d1			; LINK
	move.l	d1,d3
	lsr.l	#8,d3
	or.l	d3,d0
	move.l	d0,(a0)+
	ror.l	#8,d1
	and.l	#$ff000000,d1
	or.l	#P1LOW,d1
	move.l	d1,(a0)+
	move.l	d2,(a0)+
	move.l	#P2LO,(a0)+
	clr.l	(a0)+
	move.l	#P3LO,(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	rts

; intro sprites: d0 = layer (0-2): compose the next frame's sprites (SPTR) into OVB + d0 * $6000:
; clear the rows this layer used before, then the 8x16 tiles (SPRS, 0 = transparent) at their GB
; positions, clipped to 160x144 (fast path when the tile is fully inside horizontally)
compose:
	movem.l	d0-d7/a0-a5,-(sp)
	movea.l	SPTR,a4
	lea	OVB,a5
	lea	BROWS,a3		; this layer's used box: rows [y0, y1), columns [x0, x1) (x 4-aligned)
	move.w	d0,d1
	mulu	#$6000,d1
	adda.l	d1,a5
	lsl.w	#3,d0
	adda.w	d0,a3
	move.w	(a3),d1			; clear the box used before
	move.w	2(a3),d2
	sub.w	d1,d2
	ble.s	.c1
	subq.w	#1,d2			; rows - 1
	mulu	#160,d1
	add.w	4(a3),d1
	lea	(a5,d1.l),a1
	move.w	6(a3),d3
	sub.w	4(a3),d3
	lsr.w	#2,d3
	subq.w	#1,d3			; longs per row - 1
	moveq	#0,d0
.cr:	movea.l	a1,a2
	move.w	d3,d1
.cl:	move.l	d0,(a2)+
	dbra	d1,.cl
	lea	160(a1),a1
	dbra	d2,.cr
.c1:	move.l	#$900000,(a3)		; empty box: y0 144, y1 0
	move.l	#$a00000,4(a3)		; x0 160, x1 0
	move.w	(a4)+,d6
	beq	.dn
	subq.w	#1,d6
.sp:	move.w	(a4)+,d0		; tile
	lsl.w	#7,d0
	lea	SPRS,a0
	adda.w	d0,a0
	move.w	(a4)+,d4		; GB x
	move.w	(a4)+,d5		; GB y
	move.w	d5,d0			; grow the box (clipped)
	bpl.s	.y0
	moveq	#0,d0
.y0:	cmp.w	(a3),d0
	bge.s	.y1
	move.w	d0,(a3)
.y1:	move.w	d5,d0
	add.w	#16,d0
	cmp.w	#144,d0
	ble.s	.y2
	move.w	#144,d0
.y2:	cmp.w	2(a3),d0
	ble.s	.x0
	move.w	d0,2(a3)
.x0:	move.w	d4,d0
	bpl.s	.x1
	moveq	#0,d0
.x1:	and.w	#$fffc,d0
	cmp.w	4(a3),d0
	bge.s	.x2
	move.w	d0,4(a3)
.x2:	move.w	d4,d0
	add.w	#11,d0			; + 8, rounded up to 4
	and.w	#$fffc,d0
	cmp.w	#160,d0
	ble.s	.x3
	move.w	#160,d0
.x3:	cmp.w	6(a3),d0
	ble.s	.x4
	move.w	d0,6(a3)
.x4:	moveq	#15,d3
.ro:	move.w	d5,d1
	bmi	.rs
	cmp.w	#144,d1
	bge	.rs
	move.l	(a0),d0			; transparent row: skip
	or.l	4(a0),d0
	beq	.rs
	mulu	#160,d1
	lea	(a5,d1.l),a1
	adda.w	d4,a1
	cmp.w	#152,d4			; fully inside: 8 pixels unrolled
	bhi.s	.sl
	move.b	(a0)+,d0
	beq.s	.f0
	move.b	d0,(a1)
.f0:
	move.b	(a0)+,d0
	beq.s	.f1
	move.b	d0,1(a1)
.f1:
	move.b	(a0)+,d0
	beq.s	.f2
	move.b	d0,2(a1)
.f2:
	move.b	(a0)+,d0
	beq.s	.f3
	move.b	d0,3(a1)
.f3:
	move.b	(a0)+,d0
	beq.s	.f4
	move.b	d0,4(a1)
.f4:
	move.b	(a0)+,d0
	beq.s	.f5
	move.b	d0,5(a1)
.f5:
	move.b	(a0)+,d0
	beq.s	.f6
	move.b	d0,6(a1)
.f6:
	move.b	(a0)+,d0
	beq.s	.f7
	move.b	d0,7(a1)
.f7:
	bra.s	.rn
.sl:	move.w	d4,d1			; clipped
	moveq	#7,d2
.px:	move.b	(a0)+,d0
	beq.s	.pz
	tst.w	d1
	bmi.s	.pz
	cmp.w	#160,d1
	bge.s	.pz
	move.b	d0,(a1)
.pz:	addq.w	#1,a1
	addq.w	#1,d1
	dbra	d2,.px
	bra.s	.rn
.rs:	addq.w	#8,a0
.rn:	addq.w	#1,d5
	dbra	d3,.ro
	dbra	d6,.sp
.dn:	move.l	a4,SPTR
	movem.l	(sp)+,d0-d7/a0-a5
	rts

; generic objects: a2 = records (data.l, data width, shown width (phrases), rows, XPOS, YPOS, trans),
; d3 = count - 1, a0 = list slot (8 bpp scaled bitmaps, the screen's scale)
rawobj:	move.l	(a2)+,d4		; data
	move.l	a0,d5
	add.l	#32,d5
	lsr.l	#3,d5			; link
	lsl.l	#8,d4
	move.l	d5,d1
	lsr.l	#8,d1
	or.l	d1,d4
	move.l	d4,(a0)+
	move.w	(a2)+,d6		; data width
	move.w	(a2)+,d7		; shown width
	moveq	#0,d4
	move.w	(a2)+,d4		; rows
	subq.w	#1,d4			; HEIGHT = rows - 1 (40_hud.py)
	ror.l	#8,d5
	and.l	#$ff000000,d5
	swap	d4
	lsr.l	#2,d4
	or.l	d4,d5
	move.w	(a2)+,d0		; XPOS
	moveq	#0,d1
	move.w	(a2)+,d1		; YPOS
	lsl.l	#3,d1
	or.l	d1,d5
	addq.l	#1,d5
	move.l	d5,(a0)+
	moveq	#0,d4			; phrase 2 high: IWIDTH bits 4-9, TRANS
	move.w	d7,d4
	lsr.w	#4,d4
	tst.w	(a2)+
	beq.s	.nt
	bset	#15,d4
.nt:	move.l	d4,(a0)+
	moveq	#0,d4			; low: DWIDTH << 18, IWIDTH bits 0-3 << 28, 8 bpp, pitch 1, XPOS
	move.w	d6,d4
	swap	d4
	lsl.l	#2,d4
	moveq	#15,d1
	and.w	d7,d1
	ror.l	#4,d1
	or.l	d1,d4
	and.w	#$fff,d0
	or.w	d0,d4
	or.w	#$b000,d4
	move.l	d4,(a0)+
	clr.l	(a0)+
	move.l	#P3LO,(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	dbra	d3,rawobj
	rts

; objects: a2 = records (image, rows skipped, rows, XPOS, YPOS), d3 = count - 1, a0 = list slot
objs:
objs1:	move.w	(a2)+,d0		; image
	lsl.w	#4,d0
	lea	IMGTAB,a3
	adda.w	d0,a3
	move.w	(a2)+,d1		; rows skipped
	move.w	4(a3),d4
	mulu	d1,d4
	add.l	(a3),d4			; data
	moveq	#0,d6
	move.w	(a2)+,d6		; rows shown
	subq.w	#1,d6			; HEIGHT = rows - 1 (40_hud.py)
	move.l	a0,d5
	add.l	#32,d5
	lsr.l	#3,d5			; link
	lsl.l	#8,d4
	move.l	d5,d1
	lsr.l	#8,d1
	or.l	d1,d4
	move.l	d4,(a0)+
	ror.l	#8,d5
	and.l	#$ff000000,d5
	swap	d6
	lsr.l	#2,d6			; height << 14
	or.l	d6,d5
	move.w	(a2)+,d7		; XPOS
	moveq	#0,d1
	move.w	(a2)+,d1		; YPOS
	lsl.l	#3,d1
	or.l	d1,d5
	addq.l	#1,d5			; scaled bitmap
	move.l	d5,(a0)+
	move.l	8(a3),(a0)+
	move.l	12(a3),d1
	or.w	d7,d1
	move.l	d1,(a0)+
	clr.l	(a0)+
	move.l	#P3LO,(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	dbra	d3,objs1
	rts

; VBlank: show the list built last time (and load its screen's palette), animated overlay colours,
; then build the other list (not shown any more) for the next VBlank
isr:	movem.l	d0-d7/a0-a3,-(sp)
	move.w	BUILT,SHOWN		; the list shown now is the one built last time
	move.l	READY,d0
	move.l	d0,d1
	swap	d1
	move.l	d1,$f00020
	lea	LPAL0,a1
	cmp.l	#LIST,d0
	beq.s	.l0
	lea	LPAL1,a1
.l0:	move.l	(a1),d1
	beq.s	.np
	clr.l	(a1)
	movea.l	d1,a0
	lea	$f00400,a1
	moveq	#127,d1
.cl:	move.l	(a0)+,(a1)+
	dbra	d1,.cl
	clr.w	$f00058			; a new screen: BG black (white from a race's end until it shows: hud.s bgx)
.np:	tst.w	CLIPON			; boot logo: its palette of frame CF
	beq.s	.nc
	move.w	CF,d1
	cmp.w	CLIPF,d1
	bhs.s	.nc
	mulu	CLIPN,d1
	add.l	d1,d1
	movea.l	CLIPPAL,a1
	adda.l	d1,a1
	lea	$f00402,a0
	move.w	CLIPN,d3
	subq.w	#1,d3
.cp:	move.w	(a1)+,(a0)+
	dbra	d3,.cp
	addq.w	#1,CF
.nc:	tst.w	OVLON
	beq.s	.na
	lea	OVL+23040,a1		; animated colours: CLUT[index] = colour of frame FRAMES mod 32
	move.w	(a1)+,d3
	beq.s	.na
	subq.w	#1,d3
	move.l	FRAMES,d1
	and.w	#31,d1
	add.w	d1,d1
	lea	$f00400,a0
.an:	move.w	(a1)+,d0
	add.w	d0,d0
	move.w	(a1,d1.w),(a0,d0.w)
	lea	64(a1),a1
	dbra	d3,.an
; title ground bands: CLUT[GIDX..] = the NG colours of frame GFR (GB 40-frame cycle)
.na:	tst.w	ROADON
	beq.s	.ng
	move.w	GFR,d1
	addq.w	#1,d1
	cmp.w	#GLOOP,d1
	blo.s	.g1
	moveq	#0,d1
.g1:	move.w	d1,GFR
	mulu	#2*NG,d1
	lea	GTAB,a1
	adda.l	d1,a1
	lea	GIDX*2+$f00400,a0
	move.w	#NG-1,d3
.gl:	move.w	(a1)+,(a0)+
	dbra	d3,.gl
.ng:	move.w	#$101,$f000e0
	move.w	d0,$f000e2		; INT2: the 68000's bus priority back to normal, else the GPU starves (frozen unpack)
	addq.l	#1,$4.w
	addq.l	#1,FRAMES
	lea	LIST,a0			; build the other list
	lea	LPAL0,a1
	moveq	#0,d5			; road link adjustment (phrase 1 high)
	cmp.l	READY,a0
	bne.s	.b0
	lea	LIST1,a0
	lea	LPAL1,a1
	moveq	#2,d5
.b0:	move.l	a0,-(sp)
	move.l	PEND,d0
	beq.s	.nn
	move.l	d0,(a1)			; its palette, loaded when this list gets shown
	add.l	#512,d0
	move.l	d0,CURPIX
	clr.l	PEND
.nn:	move.l	CURPIX,d0
	move.l	#P2HI,d2
	bsr	scrobj
	tst.w	OBJON			; static object list (TIME TRIAL header, OPTIONS)
	beq.s	.nb
	lea	OBJREC,a2
	move.w	(a2)+,d3
	beq.s	.nb
	subq.w	#1,d3
	bsr	objs
.nb:	tst.w	RSON			; racer select objects
	beq.s	.nrs
	movea.l	RAWPUB,a2
	move.w	(a2)+,d3
	beq.s	.nrs
	subq.w	#1,d3
	bsr	rawobj
.nrs:	tst.w	INTRO			; intro: the published frame (sign objects + its sprite layer)
	beq.s	.ni
	movea.l	PSIGN,a2
	move.w	(a2)+,d3
	beq.s	.ie
	subq.w	#1,d3
	bsr	objs
.ie:	move.w	NEWBUF,d0
	move.w	d0,BUILT
	mulu	#$6000,d0
	add.l	#OVB,d0
	move.l	#P2HIT,d2
	bsr	scrobj
	move.w	#1,TAKEN
.ni:	tst.w	ROADON
	beq.s	.nr
	move.w	SCROLL,d2
	add.w	#SPEED,d2
	cmp.w	#PMOD,d2
	blo.s	.s1
	sub.w	#PMOD,d2
.s1:	move.w	d2,SCROLL
	lea	ROADTAB,a1
	moveq	#0,d6
	moveq	#NJ-1,d7		; groups of rows: 3 branch objects, rows
.rg:	move.w	(a1)+,d3
	moveq	#2,d4
.rb:	move.l	(a1)+,d0
	add.l	d5,d0
	move.l	d0,(a0)+
	move.l	(a1)+,(a0)+
	dbra	d4,.rb
	addq.l	#8,a0
.rl:	move.w	(a1)+,d0		; entry base (x256, mod P)
	add.w	d2,d0
	cmp.w	#PMOD,d0
	blo.s	.s2
	sub.w	#PMOD,d0
.s2:	lsr.w	#8,d0
	mulu	#176,d0
	add.l	#ROWS,d0
	lsl.l	#8,d0
	or.l	(a1)+,d0
	add.l	d5,d0
	move.l	d0,(a0)+
	move.l	(a1)+,(a0)+
	move.l	(a1)+,(a0)+
	move.l	(a1)+,(a0)+
	move.l	d6,(a0)+
	move.l	(a1)+,(a0)+
	addq.l	#8,a0
	dbra	d3,.rl
	dbra	d7,.rg
.nr:	tst.w	OVLON
	beq.s	.st
	move.l	#OVL,d0
	move.l	#P2HIT,d2
	bsr	scrobj
.st:	clr.l	(a0)+			; STOP
	move.l	#4,(a0)+
	move.l	(sp)+,READY
	movea.l	MUSV.w,a0		; menu music (src/music.s, set before gbmenu)
	jsr	(a0)
	movem.l	(sp)+,d0-d7/a0-a3
	rte
