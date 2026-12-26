"""0x4C0990 CGameEffectList::RemoveAllEffectsIgnoreMoreThenPermanent, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x4C0990, 158, 'CGameEffectList', 'CGameEffectList::RemoveAllEffectsIgnoreMoreThenPermanent', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
