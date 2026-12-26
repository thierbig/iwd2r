"""0x4C1080 CPersistantEffect::PlaySound, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x4C1080, 486, 'CPersistantEffect', 'CPersistantEffect::PlaySound', ours=('map', '?PlaySoundA@CPersistantEffect@@QAEXABVCResRef@@PAVCGameSprite@@@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
