| v0.640, ROUTE AUDIO TO (csrc/waverider/route.c): the two pieces C cannot be.
|
| ro_name_fn: the menu item's name, a std::function invoker returning a std::string by value, its
| place in a0 (as TRACK LAYERING's own, 0x400b5858): the string made there from our text by stock's
| constructor (0x401ce69e: this, the text, an allocator), its address back in d0.
|
| ro_menu_first (v0.642; v0.640's ro_menu_stub was at the builder's end): in the SETUP menu builder
| (0x400b899c), just before its first TRACK item (PLAY MODE), `movea.l (a4),a0 ; movea.l 8(a0),a6` (the
| menu's append, 0x400b8d28, 6 bytes) becomes a jsr here: the menu (a4) gets our item first (ro_menu_add),
| then the look-up, replayed. d0, d1, a0 and a1 are not live there (a0 is set by the look-up, d0 by the
| next NEW); ro_menu_add keeps d2-d7 and a2-a6 (the C ABI)

        .text

        .globl  ro_name_fn
ro_name_fn:
        link.w  %fp, #-4
        move.l  %d2, -(%sp)
        pea     -1(%fp)                         | the allocator (empty)
        pea     ro_name_text
        move.l  %a0, %d2
        move.l  %a0, -(%sp)
        jsr     0x401ce69e
        lea     12(%sp), %sp
        move.l  %d2, %d0
        move.l  -8(%fp), %d2
        unlk    %fp
        rts

        .globl  ro_menu_first
ro_menu_first:
        move.l  %a4, -(%sp)
        jsr     ro_menu_add
        addq.l  #4, %sp
        movea.l (%a4), %a0                      | stock's: the menu's vtable
        movea.l 8(%a0), %a6                     | ... and its append (vtable +8), in a6
        rts

| (RIFT v0.44: the fork's per-pattern undo hooks are not ported: the routes are the project's)

        .section .rodata
ro_name_text:
        .asciz  "ROUTE AUDIO TO"
