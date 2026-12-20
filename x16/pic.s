; Harbour Walls for Veranda: the field's cards as map entries (the
; kernel's tile mode, Veranda's vr_pic: DECISIONS V105; tools/mkpic.py's
; pictures)
;
; map_run: the cards mr_x .. mr_x + mr_w - 1 of the screen's card rows
; mr_y .. mr_y + mr_h - 1, each tile mr_base + (y & m) * P + (x & m) (a
; kind's picture: P x P tiles, P 4 or 8, m = P - 1 in mr_m; below 256) in
; palette row mr_row, straight
; into layer 0's map ($1AC00 + 256 y + 2 x). The game draws only while no
; menu or box covers a card (the kernel's covers write the map then).

.setcpu "65C02"
.export _map_run, _mr_x, _mr_y, _mr_w, _mr_h, _mr_base, _mr_row, _mr_m

VERA_ADDR_L = $9F20
VERA_ADDR_M = $9F21
VERA_ADDR_H = $9F22
VERA_DATA0  = $9F23
VERA_CTRL   = $9F25

.segment "BSS"
_mr_x:	.res 1
_mr_y:	.res 1
_mr_w:	.res 1
_mr_h:	.res 1
_mr_base: .res 1
_mr_row: .res 1                 ; the row << 4
_mr_m:	.res 1                  ; the picture's period - 1: 3 or 7
t0:	.res 1

.segment "CODE"

_map_run:
	lda _mr_w
	beq @r
	lda _mr_h
	beq @r
@row:	stz VERA_CTRL
	lda _mr_x
	asl
	sta VERA_ADDR_L
	lda _mr_y
	clc
	adc #$AC
	sta VERA_ADDR_M
	lda #$11                ; $1xxxx, increment 1
	sta VERA_ADDR_H
	lda _mr_y               ; the picture's row: base + (y & m) * (m + 1)
	and _mr_m
	asl
	asl
	ldx _mr_m               ; P is 8: once more
	cpx #7
	bne @p4
	asl
@p4:	clc
	adc _mr_base
	sta t0
	lda _mr_x
	and _mr_m
	tay
	ldx _mr_w
@c:	tya
	clc
	adc t0
	sta VERA_DATA0
	lda _mr_row
	sta VERA_DATA0
	iny
	tya
	and _mr_m
	tay
	dex
	bne @c
	inc _mr_y
	dec _mr_h
	bne @row
@r:	rts
