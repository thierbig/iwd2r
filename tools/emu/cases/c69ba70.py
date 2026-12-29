"""0x69BA70 CScreenWorldMap::DrawMap, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 60 of the 106
basic blocks of the original.
No set reaches the assertions at 0x69BB10, 0x69C037, 0x69C148, 0x69C218. No set
reaches 0x69BB8D, 0x69BF2A, 0x69BF30, 0x69BF3A, 0x69BF41, 0x69BF4B, 0x69BF5F,
0x69BF69, 0x69BF74, 0x69BF7E, 0x69BF88, 0x69BF8C, 0x69BF96, 0x69BFA0 and 23
further blocks.

Without the fix (0x69C27C, the drawing answers TRUE) the sets draw-0, draw-3,
draw-4 differ.

Full arm-for-arm read against the listings (2026-12-29), no differences: the
four unreached addresses are assert dead tails behind UtilAssert (pGame 2244,
BKRender 2358, BKTextOut 2372, marker BKRender 2390); the 0x69BF2A cluster is
the color ladder (sequence 23 / flags 8 / flags 4 / else) plus the
white-override and sub_69CB40 tint arms, all verified; the rest of the 23
further blocks are the BKLock-fail exit (returns the asserted-TRUE Render
result, so the shared epilogue's mov eax,1 is right on both paths), the
label-skip and loop-exit joins, and the count-gate FALSE tail. The exe
callees tick ours' markers: 0x792d40 GetStringLength, 0x793050 GetFontHeight
(the /(field_4A28?2:1) idiv divides the font height), 0x79e340 BKTextOut,
0x79de50 BKRender, 0x79dde0 BKUnlock; 0x559540 is ret 0x8 = (sret, pArea) so
ours' one-arg GetAreaPosition is right (the extra call-site pushes 0x1/0x0/
&rClip are BKRender's tail args).
"""
import world

CASE = world.case(0x69BA70, 2092, 'CScreenWorldMap', 'CScreenWorldMap::DrawMap')

SETS = {
    'draw-0': {'seed': 23},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 23, 'set': {'Demand#0.ret': 23}},
    'draw-4': {'seed': 23, 'set': {
        'sub_55A3A0#6.ret': 255,
        'this.m_aAreaRect.0x4.0x14': 256,
        'GetMarkerPosition#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
