"""0x6328C0 CUIControlButtonInventoryColorChoice::Render, in a made-up world (tools/emu/world.py).

9 sets: 8 found by the search, 1 written by hand; together they reach 25 of the 26
basic blocks of the original.
draw-0..7 (search): the early returns (id 35, not active and no inactive rendering,
a render count that is not 0 without the force, the base Render 0x4D5070 failing)
and the full path: FrameSet(3 or 2) 0x7ADFF0 on m_pDecal, GetColorRange 0x632A70,
IntersectRect with the control's rectangle, SetRange 0x7BF7D0 and SetPalette 0x7AE300,
the virtual CVidCell Render, TRUE.
render-fails (hand): the virtual Render returns FALSE; the assert 0x26D2 (line 9938)
fires on both sides (UtilAssert 0x780C00 at 0x632A54).
No set reaches 0x632A59: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x6328C0, 426, 'CUIControlButtonInventoryColorChoice', 'CUIControlButtonInventoryColorChoice::Render')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 372},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 20},
    'draw-7': {'seed': 22},
    'render-fails': {'seed': 5, 'set': {'CVidCell->Render#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
