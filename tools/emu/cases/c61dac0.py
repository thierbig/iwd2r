"""0x61DAC0 CUIControlButtonCharGenHairSkinAppearance::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 47 of the 87
basic blocks of the original.
No set reaches the assertions at 0x61DE79, 0x61DEBA, 0x61DF3E. No set reaches
0x61DB64 (CResRef::operator!=), 0x61DB72, 0x61DB7A, 0x61DB80
(CRes::CancelRequest), 0x61DB89, 0x61DB8D, 0x61DBCA (CResRef::operator!=),
0x61DBD8, 0x61DBE0, 0x61DBEA, 0x61DC55 (CGameObjectArray::GetShare), 0x61DC97
(CResRef::operator!=), 0x61DCA5, 0x61DCA9 and 20 further blocks.
"""
import world

CASE = world.case(0x61DAC0, 1467, 'CUIControlButtonCharGenHairSkinAppearance', 'CUIControlButtonCharGenHairSkinAppearance::Render')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
