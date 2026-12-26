"""0x620390 CUIControlButtonCharGenMemorizedArcaneSpellSelection::SetSpell, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 29 of the 30
basic blocks of the original.
No set reaches 0x62050C (CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x620390, 459, 'CUIControlButtonCharGenMemorizedArcaneSpellSelection', 'CUIControlButtonCharGenMemorizedArcaneSpellSelection::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
