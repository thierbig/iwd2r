"""0x6975E0 CUIControlButtonWorldContainerIcon::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 28
basic blocks of the original.
No set reaches the assertions at 0x6976CA, 0x6976E7. No set reaches 0x69764A
(CResRef::operator!=), 0x697664, 0x697681, 0x697692, 0x69769D
(CResRef::operator==), 0x6976AE, 0x6976B8, 0x6976E3, 0x6976FF
(CVidCell::GetCurrentFrameSize), 0x697722, 0x697753 (CVidCell::Render),
0x69778D (CVidCell::~CVidCell), 0x6977A1, 0x6977BF.
"""
import world

CASE = world.case(0x6975E0, 505, 'CUIControlButtonWorldContainerIcon', 'CUIControlButtonWorldContainerIcon::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
