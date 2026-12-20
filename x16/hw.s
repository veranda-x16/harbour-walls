; Harbour Walls for Veranda: the hot loops in assembly
;
; sprites_put: the buoys' sprite attributes (sprites 8-19, bytes 2-7)
; from the engine's bx, by, bkind, nballs, anchor
;
; gulls: the gulls' sprites (20-21), for the look only: now and then one
; glides across the harbour, 1 pixel a frame, beating its wings for a
; while; their own random numbers, nothing the engine sees
;
; snow: the Christmas harbour's falling snow (sprites 20-31), the same way
;
; (the flood fill is fill.s)

.setcpu "65C02"
.export _sprites_put
.import _bx, _by, _bkind, _nballs, _anchor
.importzp tmp1, tmp2

VERA_ADDR_L = $9F20
VERA_ADDR_M = $9F21
VERA_ADDR_H = $9F22
VERA_DATA0  = $9F23
VERA_CTRL   = $9F25

SPR_FIRST = 8
MAXBALLS  = 12
FIELD_PX  = 3 * 8               ; the field's top on the screen
PAL_FIRST = 2

; the test builds' bytes for the mouse scripts' "wait" (test.c sets them;
; here so that the map names their addresses)
.export _hw_sync, _hw_ready, _hw_lives, _hw_state, _hw_lvl
.segment "BSS"
_hw_sync:	.res 1
_hw_ready:	.res 1
_hw_lives:	.res 1
_hw_state:	.res 1
_hw_lvl:	.res 1

.segment "CODE"

_sprites_put:
	stz VERA_CTRL
	lda #$11                        ; $1xxxx, increment 1
	sta VERA_ADDR_H
	lda _anchor
	ora _anchor+1
	beq @free
	lda #3                          ; anchored: palette 3 + PAL_FIRST
@free:	sta tmp2                        ; 0: by class
	ldx #0                          ; buoy
@buoy:	txa                             ; attribute 2 of sprite SPR_FIRST + x
	asl
	asl
	asl
	clc
	adc #<($FC00 + 8 * SPR_FIRST + 2)
	sta VERA_ADDR_L
	lda #>($FC00 + 8 * SPR_FIRST + 2)
	adc #0
	sta VERA_ADDR_M
	cpx _nballs
	bcs @off
	txa
	asl
	tay
	lda _bx,y
	sta VERA_DATA0
	lda _bx+1,y
	sta VERA_DATA0
	lda _by,y
	clc
	adc #FIELD_PX
	sta VERA_DATA0
	lda _by+1,y
	adc #0
	sta VERA_DATA0
	lda #$0C                        ; in front of both layers
	sta VERA_DATA0
	lda tmp2
	bne @pal
	lda _bkind,x
@pal:	ora #$50 + PAL_FIRST            ; 16 x 16
	sta VERA_DATA0
	bra @next
@off:	lda VERA_DATA0                  ; (x, y as they are)
	lda VERA_DATA0
	lda VERA_DATA0
	lda VERA_DATA0
	stz VERA_DATA0                  ; off
@next:	inx
	cpx #MAXBALLS
	bne @buoy
	rts

;---------------------------------------------------------------- the gulls
NGULL     = 2
SPR_GULL  = 20
GULL_A    = $17C80 >> 5             ; their 3 pictures (tools/mkpic.py: SPR_PIC + 128), 128 bytes each
GULL_ROW  = 13
.export _gulls

.segment "DATA"
gwl:	.byte 150, <420               ; the frames until each comes
gwh:	.byte 0, >420
grnd:	.byte $5D
beat:	.byte 0, 1, 2, 1, 0, 0, 0, 0  ; the wing beats (then a glide)

.segment "BSS"
gxl:	.res NGULL
gxh:	.res NGULL
gyl:	.res NGULL
gyh:	.res NGULL
gdir:	.res NGULL                    ; 1: flying left (the picture flipped)
gt:	.res NGULL
gon:	.res NGULL
gtmp:	.res 1

.segment "CODE"

grand:	lda grnd                        ; grnd * 5 + 1
	asl
	asl
	sec
	adc grnd
	sta grnd
	rts

_gulls:
	ldx #0
@g:	lda gon,x
	beq @wait
	jmp @fly
@wait:	lda gwl,x                       ; waiting
	bne @w
	dec gwh,x
@w:	dec gwl,x
	lda gwl,x
	ora gwh,x
	beq @come
	jmp @next
@come:	inc gon,x                       ; it comes: from the left or the right edge
	jsr grand
	asl
	lda #0
	rol
	sta gdir,x
	beq @fromleft
	lda #<640
	sta gxl,x
	lda #>640
	sta gxh,x
	bra @y
@fromleft:
	lda #<1008
	sta gxl,x
	lda #>1008
	sta gxh,x
@y:	jsr grand                       ; y 40 .. 421
	sta gtmp
	jsr grand
	and #$7F
	clc
	adc gtmp
	sta gyl,x
	lda #0
	adc #0
	sta gyh,x
	lda gyl,x
	clc
	adc #40
	sta gyl,x
	bcc @t
	inc gyh,x
@t:	jsr grand
	sta gt,x
@fly:	inc gt,x
	lda gt,x
	and #63
	bne @move
	jsr grand                       ; a slow drift up or down
	and #$40
	beq @up
	inc gyl,x
	bne @move
	inc gyh,x
	bra @move
@up:	lda gyl,x
	bne @u
	dec gyh,x
@u:	dec gyl,x
@move:	lda gdir,x
	bne @left
	inc gxl,x
	bne @r
	inc gxh,x
@r:	lda gxh,x
	and #3
	sta gxh,x
	cmp #>640                       ; gone at x 640
	bne @put
	lda gxl,x
	cmp #<640
	bne @put
	bra @gone
@left:	lda gxl,x
	bne @l
	dec gxh,x
@l:	dec gxl,x
	lda gxh,x
	and #3
	sta gxh,x
	cmp #>1008                      ; gone at x 1008 (-16)
	bne @put
	lda gxl,x
	cmp #<1008
	bne @put
@gone:	stz gon,x                       ; another in 4 to 8 seconds
	jsr grand
	clc
	adc #240
	sta gwl,x
	lda #0
	adc #0
	sta gwh,x
@put:	stz VERA_CTRL                   ; sprite SPR_GULL + x's attributes
	lda #$11
	sta VERA_ADDR_H
	lda #>($FC00 + 8 * SPR_GULL)
	sta VERA_ADDR_M
	txa
	asl
	asl
	asl
	adc #<($FC00 + 8 * SPR_GULL)
	sta VERA_ADDR_L
	lda gt,x                        ; the picture: flapping or gliding
	and #64
	bne @glide
	lda gt,x
	lsr
	lsr
	and #7
	tay
	lda beat,y
@glide:	and #3                          ; (64 & 3: 0, the glide)
	asl
	asl
	adc #<GULL_A
	sta VERA_DATA0
	lda #>GULL_A                    ; 4 bpp
	sta VERA_DATA0
	lda gxl,x
	sta VERA_DATA0
	lda gxh,x
	sta VERA_DATA0
	lda gyl,x
	sta VERA_DATA0
	lda gyh,x
	sta VERA_DATA0
	lda gon,x
	beq @z
	lda #$0C                        ; in front of both layers
	ora gdir,x                      ; flipped flying left
@z:	sta VERA_DATA0
	lda #$50 | GULL_ROW             ; 16 x 16
	sta VERA_DATA0
@next:	inx
	cpx #NGULL
	beq @done
	jmp @g
@done:	rts

;---------------------------------------------------------------- the snow
; snow: the Christmas harbour's falling snow, for the look only: sprites
; 20-31 (the gulls' two and ten more; the gulls stay home at night), 32 x
; 32 pictures of a few flakes each (tools/mkpic.py: SNOW_PIC, row 13),
; each falling at its own speed with a little sway, between the field's
; tiles and the bitmap (z-depth 2: the text's ink stays over it). Its own
; random numbers, nothing the engine sees. A flake's y is kept 0-511,
; shown 32 higher (it comes in above the screen).
NSNOW     = 12
SPR_SNOW  = 20
SNOW_A    = $18000 >> 5             ; three pictures of 512 bytes: + 16 each
SNOW_ROW  = 13
.export _snow

.segment "DATA"
sxl:	.byte <40, <200, <330, <470, <590, <110, <260, <400, <540, <20, <170, <500
sxh:	.byte >40, >200, >330, >470, >590, >110, >260, >400, >540, >20, >170, >500
syl:	.byte <10, <300, <150, <420, <60, <220, <480, <30, <270, <380, <100, <190
syh:	.byte >10, >300, >150, >420, >60, >220, >480, >30, >270, >380, >100, >190
sspd:	.byte $70, $A0, $5C, $C8, $88, $64, $B4, $78, $98, $D8, $6C, $A8
sph:	.byte 0, 37, 90, 15, 64, 120, 7, 77, 101, 50, 25, 112
spic:	.byte 0, 16, 32, 16, 0, 32, 16, 0, 32, 0, 16, 32
srnd:	.byte $A7
sway:	.byte 0, 1, 1, 2, 2, 2, 1, 1, 0, $FF, $FF, $FE, $FE, $FE, $FF, $FF

.segment "BSS"
sfr:	.res NSNOW
stmp:	.res 1

.segment "CODE"

srand:	lda srnd                        ; srnd * 5 + 1
	asl
	asl
	sec
	adc srnd
	sta srnd
	rts

_snow:
	stz VERA_CTRL
	lda #$11                        ; $1xxxx, increment 1
	sta VERA_ADDR_H
	lda #>($FC00 + 8 * SPR_SNOW)    ; (sprites 20-31: all in one page)
	sta VERA_ADDR_M
	lda #<($FC00 + 8 * SPR_SNOW)
	sta VERA_ADDR_L
	ldx #0
@f:	lda sfr,x                       ; down by its speed (in 256ths)
	clc
	adc sspd,x
	sta sfr,x
	bcc @sway
	inc syl,x
	bne @sway
	lda syh,x
	inc a
	and #1                          ; 512: from the top again, somewhere else
	sta syh,x
	bne @sway
	jsr srand                       ; x 0 .. 636
	sta stmp
	jsr srand
	and #$3F
	clc
	adc stmp
	sta sxl,x
	lda #0
	adc #0
	sta sxh,x
	asl sxl,x
	rol sxh,x
	jsr srand
	and #$30
	cmp #$30
	bne @p
	lda #16
@p:	sta spic,x
@sway:	inc sph,x
	lda #<SNOW_A                    ; the picture
	clc
	adc spic,x
	sta VERA_DATA0
	lda #>SNOW_A                    ; 4 bpp
	sta VERA_DATA0
	lda sph,x                       ; x + its sway
	lsr
	lsr
	lsr
	and #15
	tay
	lda sway,y
	sta stmp
	clc
	adc sxl,x
	sta VERA_DATA0
	lda stmp
	bmi @neg
	lda #0
	bra @hi
@neg:	lda #$FF
@hi:	adc sxh,x
	and #3
	sta VERA_DATA0
	lda syl,x                       ; y - 32
	sec
	sbc #32
	sta VERA_DATA0
	lda syh,x
	sbc #0
	and #3
	sta VERA_DATA0
	lda #$08                        ; between the tiles and the bitmap
	sta VERA_DATA0
	lda #$A0 | SNOW_ROW             ; 32 x 32
	sta VERA_DATA0
	inx
	cpx #NSNOW
	beq @done
	jmp @f
@done:	rts
;---------------------------------------------------------------- the palette's turns
; pal_turn: from the interrupt, every frame: cycle 0 (the day's wave
; crests) or cycles 1-3 (the Christmas harbour's reflections, walls' bulbs
; and firs' bulbs), each turning its colours round one place every so many
; frames (pic.inc, from tools/mkpic.py)
.export _pal_turn
.import _xmas

.segment "RODATA"
.include "pic.inc"

.segment "BSS"
ct:	.res CYC_N                      ; frames since the last turn
cp:	.res CYC_N                      ; the colour now in the first entry
cend:	.res 1
cj:	.res 1
ck:	.res 1

.segment "CODE"

_pal_turn:
	ldx #0                          ; the day: cycle 0
	ldy #1
	lda _xmas
	beq @l
	ldx #1                          ; Christmas: 1-3
	ldy #CYC_N
@l:	sty cend
@c:	inc ct,x
	lda ct,x
	cmp cyc_t,x
	bcc @next
	stz ct,x
	inc cp,x
	lda cp,x
	cmp cyc_n,x
	bcc @ok
	stz cp,x
@ok:	stz VERA_CTRL
	lda cyc_al,x
	sta VERA_ADDR_L
	lda cyc_am,x
	sta VERA_ADDR_M
	lda #$11
	sta VERA_ADDR_H
	lda cp,x
	sta cj
	lda cyc_n,x
	sta ck
@w:	lda cj                          ; entry k: colour (cp + k) mod n
	asl
	clc
	adc cyc_o,x
	tay
	lda cyc_c,y
	sta VERA_DATA0
	lda cyc_c+1,y
	sta VERA_DATA0
	inc cj
	lda cj
	cmp cyc_n,x
	bcc @nw
	stz cj
@nw:	dec ck
	bne @w
@next:	inx
	cpx cend
	bne @c
	rts
