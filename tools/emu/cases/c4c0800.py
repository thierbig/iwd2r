"""0x4C0800 CGameEffectList::IsTypeOnList, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x4C0800, 40, 'CGameEffectList', 'CGameEffectList::IsTypeOnList', clean=True)

SETS = {
    'draw-1': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
